"""One shared decoder, bounded final queue and replaceable draft work."""

import asyncio
from collections import deque

from phowhisper.pipeline import transcribe
from phowhisper.text.transcript import normalize_display


class Overloaded(Exception):
    pass


def decode(window):
    return transcribe(window.waveform())


class Worker:
    def __init__(self, decoder=decode, limit=4):
        self.decoder, self.limit = decoder, limit
        self.finals = deque()
        self.drafts = {}
        self.wake = asyncio.Event()
        self.task = None
        self.peak = 0

    def start(self):
        self.task = asyncio.create_task(self._run())

    async def close(self):
        self.task.cancel()
        await asyncio.gather(self.task, return_exceptions=True)

    def submit(self, owner, window):
        if window.final:
            self.drafts.pop(owner, None)
            if len(self.finals) >= self.limit:
                raise Overloaded
            self.finals.append((owner, window))
        else:
            self.drafts[owner] = window
        self.peak = max(self.peak, len(self.finals) + len(self.drafts))
        self.wake.set()

    def remove(self, owner):
        self.drafts.pop(owner, None)
        self.finals = deque(x for x in self.finals if x[0] is not owner)

    async def _run(self):
        while True:
            await self.wake.wait()
            if self.finals:
                owner, window = self.finals.popleft()
            elif self.drafts:
                owner = next(iter(self.drafts))
                window = self.drafts.pop(owner)
            else:
                self.wake.clear()
                continue
            try:
                text = normalize_display(await asyncio.to_thread(self.decoder, window))
            except Exception:
                owner.fail()
            else:
                owner.result(window, text)


class Results:
    def __init__(self, worker):
        self.worker = worker
        self.queue = asyncio.Queue(maxsize=8)
        self.failed = asyncio.Event()
        self.error_code = None
        self.closed = False
        self.pending = 0
        self.sealed = 0
        self.draining = False

    def fail(self, code="worker_failed"):
        if not self.closed:
            self.error_code = code
            self.failed.set()

    def submit(self, window):
        self.worker.submit(self, window)
        if window.final:
            self.sealed = window.segment_id
            self.pending += 1

    def drain(self):
        self.draining = True
        self.worker.drafts.pop(self, None)
        if not self.pending:
            self.emit({"type": "completed"})

    def emit(self, event):
        try:
            self.queue.put_nowait(event)
        except asyncio.QueueFull:
            self.fail("overloaded")

    def result(self, window, text):
        if self.closed or (
            not window.final
            and (self.draining or window.segment_id <= self.sealed or not text)
        ):
            return
        self.emit(
            dict(
                type="final" if window.final else "partial",
                segment_id=window.segment_id,
                revision=window.revision,
                start_sample=window.start,
                end_sample=window.end,
                text=text,
            )
        )
        if window.final:
            self.pending -= 1
            if self.draining and not self.pending:
                self.emit({"type": "completed"})

    def close(self):
        self.closed = True
        self.worker.remove(self)
