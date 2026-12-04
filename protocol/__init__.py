"""Shared Live v1 wire contract."""

import json
from importlib.resources import files

from jsonschema import Draft7Validator


def load(name):
    return json.loads(files(__package__).joinpath(name).read_text(encoding="utf-8"))


SETTINGS = load("live-v1.settings.json")
VALIDATOR = Draft7Validator(load("live-v1.schema.json"))


def allows(state, sender, kind):
    return kind in SETTINGS["states"].get(state, {}).get(sender, ())


def valid(state, sender, message):
    return VALIDATOR.is_valid(message) and allows(state, sender, message["type"])


def valid_pcm(state, length):
    return (
        allows(state, "client", "pcm")
        and 0 < length <= SETTINGS["max_frame_bytes"]
        and length % 2 == 0
    )
