"""CPU-only, synthetic audio/weights; never downloads a model or corpus."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from training.lora import FeatureCache, attach_lora, check_speakers, snapshot_hash
from training.local.data import load_manifest
from training.prepare_pilot import export_split, read_audio


@pytest.fixture
def tiny():
    torch = pytest.importorskip("torch")
    hf = pytest.importorskip("transformers")
    pytest.importorskip("peft")
    from tokenizers import Tokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace

    backend = Tokenizer(
        WordLevel(
            {
                "[PAD]": 0,
                "[BOS]": 1,
                "[EOS]": 2,
                "vi": 3,
                "transcribe": 4,
                "notimestamps": 5,
                "xin": 6,
                "chao": 7,
                "[UNK]": 8,
            },
            unk_token="[UNK]",
        )
    )
    backend.pre_tokenizer = Whitespace()
    tokenizer = hf.PreTrainedTokenizerFast(
        tokenizer_object=backend,
        pad_token="[PAD]",
        bos_token="[BOS]",
        eos_token="[EOS]",
        unk_token="[UNK]",
    )
    tokenizer.prefix_tokens = [1]

    class Processor:
        model_input_names = ["input_features"]
        feature_extractor = hf.WhisperFeatureExtractor(chunk_length=1)

        def __init__(self):
            self.tokenizer = tokenizer

        def batch_decode(self, *args, **kwargs):
            return self.tokenizer.batch_decode(*args, **kwargs)

        def save_pretrained(self, path):
            self.tokenizer.save_pretrained(path)
            self.feature_extractor.save_pretrained(path)

    config = hf.WhisperConfig(
        vocab_size=16,
        num_mel_bins=80,
        d_model=8,
        encoder_layers=1,
        decoder_layers=1,
        encoder_attention_heads=1,
        decoder_attention_heads=1,
        encoder_ffn_dim=16,
        decoder_ffn_dim=16,
        max_source_positions=50,
        max_target_positions=448,
        pad_token_id=0,
        bos_token_id=1,
        eos_token_id=2,
        decoder_start_token_id=1,
        suppress_tokens=[],
        begin_suppress_tokens=[],
    )
    model = hf.WhisperForConditionalGeneration(config)
    model.generation_config.is_multilingual = True
    model.generation_config.lang_to_id = {"<|vi|>": 3}
    model.generation_config.task_to_id = {"transcribe": 4}
    model.generation_config.no_timestamps_token_id = 5
    model.generation_config.max_new_tokens = 2
    torch.set_num_threads(1)
    return model, Processor()


def rows(tmp_path, name, frequency=220):
    sf = pytest.importorskip("soundfile")
    audio = tmp_path / f"{name}.wav"
    sf.write(
        audio, 0.1 * np.sin(2 * np.pi * frequency * np.arange(1600) / 16000), 16000
    )
    manifest = tmp_path / f"{name}.json"
    manifest.write_text(
        json.dumps(
            [
                dict(
                    id=name,
                    audio_path=audio.name,
                    reference="xin chao",
                    speaker_id=name,
                    region="North",
                )
            ]
        )
    )
    return manifest


def test_speaker_leak_and_portable_identity():
    a = [dict(id="a", sha256="a", speaker_id="same")]
    b = [dict(id="b", sha256="b", speaker_id="same")]
    with pytest.raises(ValueError, match="speaker_id"):
        check_speakers(a, b)
    b[0]["speaker_id"] = "different"
    check_speakers(a, b)  # no absolute paths required
    b[0]["session_id"] = a[0]["session_id"] = "session"
    with pytest.raises(ValueError, match="session_id"):
        check_speakers(a, b)


def test_cache_reuses_and_invalidates(tmp_path, tiny):
    _, processor = tiny
    data = load_manifest(rows(tmp_path, "train"))
    cache = FeatureCache(data, processor, tmp_path / "cache")
    expected = cache[0]
    Path(data[0]["audio_path"]).unlink()
    np.testing.assert_equal(cache[0]["input_features"], expected["input_features"])
    data[0]["reference"] = "chao"
    with pytest.raises((OSError, RuntimeError)):
        cache[0]  # changed transcript must miss the cache and try reading audio
    assert len(list((tmp_path / "cache").glob("*.npz"))) == 1


def test_lora_gradient_save_reload_merge(tmp_path, tiny):
    import copy
    import torch
    from peft import PeftModel

    base, _ = tiny
    original = copy.deepcopy(base)
    adapted = attach_lora(base)
    trainable = {name: p for name, p in adapted.named_parameters() if p.requires_grad}
    assert len(trainable) == 8  # q/v x self/cross attention x A/B
    features, labels = torch.randn(1, 80, 100), torch.tensor([[6, 7, 2]])
    loss = adapted(input_features=features, labels=labels).loss
    assert torch.isfinite(loss)
    loss.backward()
    assert all(p.grad is not None for p in trainable.values())
    assert any(p.grad.abs().sum() > 0 for p in trainable.values())
    assert all(
        p.grad is None for n, p in adapted.named_parameters() if "lora_" not in n
    )
    torch.optim.AdamW(trainable.values(), lr=0.01).step()
    adapted.eval()
    expected = adapted(input_features=features, labels=labels).logits.detach()
    adapted.save_pretrained(tmp_path / "adapter")
    reloaded = PeftModel.from_pretrained(original, tmp_path / "adapter").eval()
    torch.testing.assert_close(
        reloaded(input_features=features, labels=labels).logits, expected
    )
    merged = reloaded.merge_and_unload().eval()
    torch.testing.assert_close(
        merged(input_features=features, labels=labels).logits,
        expected,
        atol=1e-5,
        rtol=1e-4,
    )


def test_export_balances_regions_and_bounds_scan(tmp_path, tiny):
    _, processor = tiny
    source = load_manifest(rows(tmp_path, "source"))[0]
    output = tmp_path / "pilot"
    (output / "audio").mkdir(parents=True)
    candidates = [
        dict(source, id=str(i), speaker_id=str(i), region=r)
        for i, r in enumerate(("North", "Central", "South"))
    ]
    # Distinct waveforms: duplicate audio must not be accepted across regions.
    for i, row in enumerate(candidates):
        row["audio_path"] = load_manifest(rows(tmp_path, f"src{i}", 220 + i * 70))[0][
            "audio_path"
        ]
    report = export_split(candidates, output, "train", 0.15, processor.tokenizer)
    assert report["clips"] == 3
    assert set(report["seconds_by_region"]) == {"North", "Central", "South"}
    check_speakers(load_manifest(output / "train.json"))
    with pytest.raises(ValueError, match="Insufficient region"):
        export_split(candidates[:1], output, "dev", 0.15, processor.tokenizer)


def test_resample_and_hash_portability(tmp_path):
    sf = pytest.importorskip("soundfile")
    path = tmp_path / "stereo.wav"
    sf.write(path, np.zeros((8000, 2)), 8000)
    assert read_audio(dict(audio_path=str(path))).shape == (16000,)
    import shutil

    source, target = tmp_path / "base", tmp_path / "relocated"
    source.mkdir()
    (source / "config.json").write_text("{}")
    shutil.copytree(source, target)
    assert snapshot_hash(source) == snapshot_hash(target)
    (target / "config.json").write_text('{"changed": true}')
    assert snapshot_hash(source) != snapshot_hash(target)


def test_trainer_evaluate_merge_and_resume_guards(tmp_path, tiny, monkeypatch):
    import copy
    from training import lora

    base, processor = tiny
    monkeypatch.setattr(
        lora, "load_model", lambda *a, **kw: (copy.deepcopy(base), processor)
    )
    source = tmp_path / "base"
    source.mkdir()
    (source / "config.json").write_text("{}")
    args = SimpleNamespace(
        model=source,
        train=rows(tmp_path, "train"),
        validation=rows(tmp_path, "dev", 330),
        output=tmp_path / "run",
        cache=tmp_path / "cache",
        resume=None,
        device="cpu",
        seed=42,
        epochs=1,
        batch=1,
        accumulation=1,
        learning_rate=1e-3,
    )
    trainer = lora.train(args)
    assert trainer.state.global_step == 1
    lora.smoke(SimpleNamespace(model=source, train=args.train, device="cpu", batch=1))
    assert (args.output / "best" / "adapter_model.safetensors").is_file()
    assert json.loads((args.output / "selection.json").read_text())["dev_wer"] >= 0
    checkpoint = next(args.output.glob("checkpoint-*"))
    assert (checkpoint / "optimizer.pt").exists()
    with pytest.raises(ValueError, match="not empty"):
        lora.train(args)
    args.resume = checkpoint
    args.learning_rate = 0.1
    with pytest.raises(ValueError, match="provenance differs"):
        lora.train(args)
    args.learning_rate = 1e-3
    test = SimpleNamespace(
        model=source,
        run=args.output,
        test=rows(tmp_path, "test", 440),
        output=tmp_path / "test-metrics.json",
        cache=args.cache,
        device="cpu",
        baseline=False,
    )
    assert lora.evaluate(test)["wer"] >= 0
    test.output = tmp_path / "baseline-test.json"
    test.baseline = True
    assert lora.evaluate(test)["baseline"]
    lora.merge(
        SimpleNamespace(
            model=source, run=args.output, output=tmp_path / "merged", device="cpu"
        )
    )
    assert (tmp_path / "merged" / "model.safetensors").exists()


def test_resume_relocated_matches_uninterrupted(tmp_path, tiny, monkeypatch):
    import copy
    import shutil
    import torch
    import transformers as hf
    from safetensors.torch import load_file
    from training import lora

    base, processor = tiny
    monkeypatch.setattr(
        lora, "load_model", lambda *a, **kw: (copy.deepcopy(base), processor)
    )
    source = tmp_path / "base"
    source.mkdir()
    (source / "config.json").write_text("{}")
    args = SimpleNamespace(
        model=source,
        train=rows(tmp_path, "train"),
        validation=rows(tmp_path, "dev", 330),
        output=tmp_path / "full",
        cache=tmp_path / "cache",
        resume=None,
        device="cpu",
        seed=42,
        epochs=2,
        batch=1,
        accumulation=1,
        learning_rate=1e-3,
    )
    assert lora.train(args).state.global_step == 2
    expected = load_file(
        str(args.output / "checkpoint-2" / "adapter_model.safetensors")
    )
    original_train = hf.Seq2SeqTrainer.train

    class Stop(hf.TrainerCallback):
        def on_save(self, args, state, control, **kwargs):
            control.should_training_stop = True

    def interrupted(self, *a, **kw):
        self.add_callback(Stop())
        return original_train(self, *a, **kw)

    args.output = tmp_path / "interrupted"
    with monkeypatch.context() as patch:
        patch.setattr(hf.Seq2SeqTrainer, "train", interrupted)
        assert lora.train(args).state.global_step == 1
    relocated = tmp_path / "relocated"
    shutil.copytree(args.output, relocated)
    shutil.rmtree(args.output)  # old best-checkpoint absolute path is unavailable
    args.output = relocated
    args.resume = relocated / "checkpoint-1"
    assert lora.train(args).state.global_step == 2
    actual = load_file(str(relocated / "checkpoint-2" / "adapter_model.safetensors"))
    for key in expected:
        torch.testing.assert_close(actual[key], expected[key], rtol=0, atol=0)


def test_manifest_checksum_tamper_rejected(tmp_path):
    manifest = rows(tmp_path, "tamper")
    data = json.loads(manifest.read_text())
    data[0]["sha256"] = "incorrect"
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_manifest(manifest)


def test_complete_local_export_and_license_guard(tmp_path, tiny, monkeypatch):
    import transformers as hf
    from training import prepare_pilot

    _, processor = tiny
    monkeypatch.setattr(
        hf.WhisperProcessor, "from_pretrained", lambda *a, **kw: processor
    )
    candidates = tmp_path / "candidates"
    candidates.mkdir()
    for split_index, split in enumerate(("train", "validation", "test")):
        records = []
        for region_index, region in enumerate(("North", "Central", "South")):
            name = f"{split}-{region}"
            source = rows(candidates, name, 200 + split_index * 100 + region_index * 20)
            records.extend(
                dict(r, region=region) for r in json.loads(source.read_text())
            )
        (candidates / f"{split}.json").write_text(json.dumps(records))
    base = tmp_path / "base"
    base.mkdir()
    (base / "config.json").write_text("{}")
    args = SimpleNamespace(
        model=base,
        candidates=candidates,
        output=tmp_path / "export",
        revision=prepare_pilot.REVISION,
        minutes=[0.001] * 3,
        max_candidates=30,
        acknowledge_license=False,
    )
    with pytest.raises(ValueError, match="rights"):
        prepare_pilot.run(args)
    assert not args.output.exists()
    args.acknowledge_license = True
    summary = prepare_pilot.run(args)
    assert all(split["clips"] == 3 for split in summary.values())
    assert not (args.output / "INCOMPLETE.json").exists()
    assert (args.output / "provenance.json").is_file()
    check_speakers(*(load_manifest(args.output / f"{s}.json") for s in summary))


def test_notebook_code_is_valid_and_has_no_outputs():
    notebook = json.loads(
        (Path(__file__).parents[2] / "notebooks/kaggle_lora.ipynb").read_text()
    )
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            compile("".join(cell["source"]), "notebook", "exec")
            assert cell["execution_count"] is None and cell["outputs"] == []
