"""Per-connection PCM segmentation. No transport or decoder dependencies."""

from dataclasses import dataclass

import numpy as np

RATE = 16000
FRAME = 512


@dataclass(frozen=True)
class Window:
    segment_id: int
    revision: int
    start: int
    pcm: bytes
    final: bool

    @property
    def end(self):
        return self.start + len(self.pcm) // 2

    def waveform(self):
        return np.frombuffer(self.pcm, dtype="<i2").astype(np.float32) / 32768


class Silero:
    """Share only the ONNX session, never its recurrent buffers."""

    def __init__(self):
        from faster_whisper.vad import get_vad_model

        self.session = get_vad_model().session
        self.h = np.zeros((1, 1, 128), dtype=np.float32)
        self.c = self.h.copy()
        self.context = np.zeros((1, 64), dtype=np.float32)

    def __call__(self, frame):
        wave = np.frombuffer(frame, dtype="<i2").astype(np.float32)[None] / 32768
        x = np.concatenate((self.context, wave), axis=1)
        result, self.h, self.c = self.session.run(
            None, {"input": x, "h": self.h, "c": self.c}
        )
        self.context = wave[:, -64:].copy()
        return result.item() >= 0.5


class Session:
    def __init__(self, vad, *, pre=8, pause=20, maximum=625, cadence=24):
        if not 0 <= pre < maximum or min(pause, cadence) < 1:
            raise ValueError("Invalid segmentation settings")
        self.vad = vad
        self.pre, self.pause, self.maximum, self.cadence = pre, pause, maximum, cadence
        self.tail = bytearray()
        self.roll = bytearray()
        self.active = bytearray()
        self.position = self.start = self.segment = self.revision = self.quiet = (
            self.voiced
        ) = 0
        self.closed = False

    def _window(self, final):
        self.revision += 1
        result = Window(
            self.segment, self.revision, self.start, bytes(self.active), final
        )
        if final:
            self.active.clear()
            self.quiet = self.voiced = 0
        return result

    def _frame(self, pcm):
        voiced = self.vad(pcm.ljust(FRAME * 2, b"\0"))
        start = self.position
        self.position += len(pcm) // 2
        if not self.active:
            if not voiced:
                self.roll.extend(pcm)
                del self.roll[: max(0, len(self.roll) - self.pre * FRAME * 2)]
                return None
            self.segment += 1
            self.revision = 0
            self.start = start - len(self.roll) // 2
            self.active.extend(self.roll)
            self.roll.clear()
        self.active.extend(pcm)
        self.quiet = 0 if voiced else self.quiet + 1
        if self.quiet >= self.pause or len(self.active) >= self.maximum * FRAME * 2:
            return self._window(True)
        if voiced:
            self.voiced += 1
            if self.voiced % self.cadence == 0:
                return self._window(False)
        return None

    def feed(self, pcm):
        if self.closed or len(pcm) % 2 or not 0 < len(pcm) <= 6400:
            raise ValueError("Invalid PCM frame or session closed")
        self.tail.extend(pcm)
        while len(self.tail) >= FRAME * 2:
            window = self._frame(bytes(self.tail[: FRAME * 2]))
            del self.tail[: FRAME * 2]
            if window:
                yield window

    def stop(self):
        if self.tail:
            window = self._frame(bytes(self.tail))
            if window and window.final:
                yield window
        if self.active:
            yield self._window(True)
        self.close()

    def close(self):
        self.closed = True
        self.tail.clear()
        self.roll.clear()
        self.active.clear()
        self.vad = None
