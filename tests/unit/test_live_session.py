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
