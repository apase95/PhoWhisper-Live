from phowhisper.live_session import FRAME, Session

SPEECH = b"\x00\x20" * FRAME
SILENCE = bytes(FRAME * 2)


def session(**options):
    return Session(lambda frame: any(frame), **options)


def test_preroll_split_stop_and_silence():
    a = session(pre=1, pause=2, cadence=1)
    assert not list(a.feed(SILENCE * 2 + SPEECH[:12]))
    [draft] = a.feed(SPEECH[12:])
    assert (draft.start, draft.end, draft.final) == (FRAME, FRAME * 3, False)
    assert not list(a.feed(SPEECH[:16]))
    [final] = a.stop()
    assert final.final and final.pcm == SILENCE + SPEECH + SPEECH[:16]
    assert final.revision > draft.revision and not a.active and a.vad is None
    b = session()
    assert not list(b.feed(SILENCE)) and not list(b.stop())


def test_continuous_split_pause_and_independent_session():
    a = session(maximum=3, pre=0, pause=2, cadence=2)
    b = session()
    assert not list(b.feed(SILENCE))
    draft, final = a.feed(SPEECH * 3)
    [next_final] = a.feed(SPEECH + SILENCE * 2)
    assert draft.segment_id == final.segment_id == 1
    assert next_final.segment_id == 2 and next_final.start == final.end
    assert b.position == FRAME and not list(b.stop())


def test_network_frame_sizes_do_not_change_segment_boundaries():
    waveform = SILENCE * 3 + SPEECH * 27 + SILENCE * 3 + SPEECH * 5 + SPEECH[:14]

    def run(frame_bytes):
        core = session(pre=2, pause=2, maximum=9, cadence=3)
        events = []
        for i in range(0, len(waveform), frame_bytes):
            events.extend(core.feed(waveform[i : i + frame_bytes]))
            assert len(core.active) <= 9 * FRAME * 2
            assert len(core.tail) < FRAME * 2
        events.extend(core.stop())
        assert not (core.active or core.tail or core.roll)
        return events

    small = run(318)
    assert small == run(6400)
    finals = [window for window in small if window.final]
    assert all(a.end <= b.start for a, b in zip(finals, finals[1:]))
    assert finals[-1].end == len(waveform) // 2
