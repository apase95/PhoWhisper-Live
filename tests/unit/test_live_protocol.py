import pytest

pytest.importorskip("jsonschema")

from protocol import load, valid, valid_pcm


@pytest.mark.parametrize(
    "fixture", load("live-v1.fixtures.json"), ids=lambda f: f["name"]
)
def test_shared_fixture(fixture):
    state = fixture["state"]
    actual = (
        valid_pcm(state, fixture["pcm_bytes"])
        if "pcm_bytes" in fixture
        else valid(state, fixture["sender"], fixture["message"])
    )
    assert actual == fixture["valid"]
