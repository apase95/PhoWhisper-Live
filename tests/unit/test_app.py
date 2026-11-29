import sys
from types import SimpleNamespace
from unittest.mock import Mock

import gradio as gr
import numpy as np
import pytest
import soundfile as sf

from app.web import callbacks


@pytest.fixture
def wav(tmp_path):
    path = tmp_path / "sample.wav"
    sf.write(path, np.zeros(1600), 16000)
    return str(path)


def test_forward_and_limit(wav, tmp_path, monkeypatch):
    transcribe = Mock(return_value="xin chào")
    monkeypatch.setitem(
        sys.modules, "phowhisper.pipeline", SimpleNamespace(transcribe=transcribe)
    )
    assert callbacks.run_transcription(wav, False) == "xin chào"
    transcribe.assert_called_with(wav, rescore=False)
    with pytest.raises(gr.Error, match="disabled"):
        callbacks.run_transcription(wav, True)
    long = tmp_path / "long.wav"
    sf.write(long, np.zeros(30 * 16000 + 1), 16000)
    with pytest.raises(gr.Error, match="disabled"):
        callbacks.run_transcription(str(long), True)
    assert transcribe.call_count == 1
    assert callbacks.run_transcription(str(long), False) == "xin chào"
    boundary = tmp_path / "boundary.wav"
    sf.write(boundary, np.zeros(30 * 16000), 16000)
    with pytest.raises(gr.Error, match="disabled"):
        callbacks.run_transcription(str(boundary), True)


@pytest.mark.parametrize("path", [None, "", "/missing/private.wav"])
def test_missing(path):
    with pytest.raises(gr.Error):
        callbacks.run_transcription(path)
    assert callbacks.clear_outputs() == (None, "")
    assert callbacks.render_spectrogram(None) is None


def test_invalid_and_safe_errors(tmp_path, wav, monkeypatch):
    for name, content in (("bad.wav", b"private"), ("empty.wav", b"")):
        path = tmp_path / name
        path.write_bytes(content)
        with pytest.raises(gr.Error) as error:
            callbacks.run_transcription(str(path))
        assert str(path) not in str(error.value)
    path = tmp_path / "other.flac"
    sf.write(path, np.zeros(100), 16000)
    with pytest.raises(gr.Error):
        callbacks.run_transcription(str(path))
    transcribe = Mock(side_effect=RuntimeError("secret transcript /private"))
    monkeypatch.setitem(
        sys.modules, "phowhisper.pipeline", SimpleNamespace(transcribe=transcribe)
    )
    with pytest.raises(gr.Error) as error:
        callbacks.run_transcription(wav)
    assert "secret" not in str(error.value)


def test_plot_cleanup(wav):
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure

    before = plt.get_fignums()
    figure = callbacks.render_spectrogram(wav)
    assert isinstance(figure, Figure)
    assert plt.get_fignums() == before
    assert gr.Plot().postprocess(figure).plot


def test_real_blocks_and_launch(monkeypatch):
    from app.web.app import build_app
    from app.web.cli import main

    ui = build_app()
    config = ui.get_config_file()
    audio = next(c for c in config["components"] if c["type"] == "audio")
    assert audio["props"]["sources"] == ["upload", "microphone"]
    assert len(config["dependencies"]) >= 3
    assert any(d["queue"] is False for d in config["dependencies"])
    inference = next(
        fn for fn in ui.fns.values() if fn.fn is callbacks.run_transcription
    )
    assert inference.concurrency_limit == 1
    assert inference.concurrency_id == "local-inference"
    assert not any(c["type"] == "dropdown" for c in config["components"])
    assert len(inference.inputs) == 2 and len(inference.outputs) == 1
    assert (
        next(c for c in config["components"] if c["type"] == "checkbox")["props"][
            "value"
        ]
        is False
    )
    launch = Mock()
    monkeypatch.setattr(gr.Blocks, "launch", launch)
    main(["--port", "7870"])
    assert launch.call_args.kwargs == dict(
        server_name="127.0.0.1", server_port=7870, share=False, show_error=False
    )


def test_empty_frames_and_disguised_audio(tmp_path):
    path = tmp_path / "empty.wav"
    sf.write(path, np.zeros(0), 16000)
    with pytest.raises(gr.Error):
        callbacks.run_transcription(str(path))
    sf.write(path, np.zeros(100), 16000, format="FLAC")
    with pytest.raises(gr.Error):
        callbacks.run_transcription(str(path))


def test_cli_invalid_port():
    from app.web.cli import main

    with pytest.raises(SystemExit) as error:
        main(["--port", "0"])
    assert error.value.code == 2
