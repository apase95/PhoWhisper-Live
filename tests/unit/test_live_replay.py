import pytest

pytest.importorskip("jiwer")
from benchmarks.live_replay import digest, errors


def test_boundary_and_accent_preservation():
    hypothesis, metrics = errors("xin chào bạn 12", ["xin chào chào", "bạn 21"])
    assert hypothesis == "xin chào chào bạn 21"
    assert metrics == dict(
        boundary_insertions=1, boundary_deletions=0, numeric_mismatch=True
    )


def test_digest_includes_config(tmp_path):
    artifact = tmp_path / "config.json"
    artifact.write_text("{}")
    first = digest(tmp_path)
    artifact.write_text('{"changed": true}')
    assert first != digest(tmp_path)
