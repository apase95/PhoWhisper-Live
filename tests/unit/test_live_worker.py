import asyncio
from threading import Event

import pytest

from phowhisper.live_session import Window
from phowhisper.live_worker import Overloaded, Results, Worker


def test_slow_worker_discards_late_partial_and_preserves_final():
    async def run():
        entered, release = Event(), Event()

        def decoder(window):
            entered.set()
            assert release.wait(3)
            return " Xin   chào "

        worker = Worker(decoder, limit=1)
        worker.start()
        owner = Results(worker)
        other = Results(worker)
        win = lambda revision, final=False: Window(1, revision, 0, b"\x01\x02", final)
        try:
            owner.submit(win(1))
            assert await asyncio.to_thread(entered.wait, 2)
            for revision in range(2, 100):
                owner.submit(win(revision))
            assert len(worker.drafts) == 1
            owner.submit(win(100, True))
            with pytest.raises(Overloaded):
                other.submit(win(1, True))
            owner.drain()
            release.set()
            final = await asyncio.wait_for(owner.queue.get(), 3)
            assert (final["type"], final["revision"], final["text"]) == (
                "final",
                100,
                "Xin chào",
            )
            assert (await asyncio.wait_for(owner.queue.get(), 3))["type"] == "completed"
        finally:
            release.set()
            owner.close()
            other.close()
            await worker.close()

    asyncio.run(run())


def test_decoder_failure_isolated_from_other_session():
    async def run():
        def decoder(window):
            if window.pcm == b"\0\0":
                raise ValueError("synthetic decode failure")
            return "Xin chào"

        worker = Worker(decoder)
        worker.start()
        broken, healthy = Results(worker), Results(worker)
        try:
            broken.submit(Window(1, 1, 0, b"\0\0", True))
            await asyncio.wait_for(broken.failed.wait(), 1)
            assert broken.error_code == "worker_failed"
            broken.close()
            healthy.submit(Window(1, 1, 0, b"\x01\0", True))
            healthy.drain()
            assert (await asyncio.wait_for(healthy.queue.get(), 1))["type"] == "final"
            assert (await asyncio.wait_for(healthy.queue.get(), 1))[
                "type"
            ] == "completed"
        finally:
            broken.close()
            healthy.close()
            await worker.close()

    asyncio.run(run())
