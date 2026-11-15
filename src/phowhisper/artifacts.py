"""Validate trusted, operator-provided native small checkpoints without loading weights."""

SMALL_DIMS = {
    "n_mels": 80,
    "n_audio_ctx": 1500,
    "n_audio_state": 768,
    "n_audio_head": 12,
    "n_audio_layer": 12,
    "n_vocab": 51865,
    "n_text_ctx": 448,
    "n_text_state": 768,
    "n_text_head": 12,
    "n_text_layer": 12,
}


def verify_small_dims(dims):
    values = dims if isinstance(dims, dict) else vars(dims)
    if any(values.get(key) != value for key, value in SMALL_DIMS.items()):
        raise ValueError("Only multilingual Whisper-small artifacts are supported")
