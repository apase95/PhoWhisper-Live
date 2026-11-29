"""Offline checks: synthetic waveforms; only model/VAD boundaries are mocked."""

import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

# Dependency startup is outside unittest's logic-only execution timer.
from phowhisper import pipeline, rescorer
from phowhisper.longform import LongFormConfig, Segment, plan_chunks, run_longform


def segment(text="xin chào", score=-0.2):
    return Segment(0, 1, text, avg_logprob=score)


class LongFormSmoke(unittest.TestCase):
    def test_chunks_cover_long_speech_without_overlap_and_preserve_offset(self):
        config = LongFormConfig(max_chunk_seconds=25, full_audio=False)
        chunks = plan_chunks([(2, 65)], 70, config)
        self.assertAlmostEqual(chunks[0][0], 1.8)
        self.assertAlmostEqual(chunks[-1][1], 65.2)
        self.assertTrue(all(0 < end - start <= 25 for start, end in chunks))
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(chunks, chunks[1:])))
        backend = Mock()
        backend.decode.return_value = [segment()]
        result = run_longform(
            np.zeros(70 * 16000, np.float32), backend, [(2, 65)], config
        )
        self.assertAlmostEqual(result.segments[0].start, 1.8)
        self.assertEqual(len(result.chunks), 3)
        self.assertLessEqual(result.segments[-1].end, 70)

    def test_full_audio_decodes_every_sample_even_when_vad_misses_speech(self):
        audio = np.linspace(-1, 1, 70 * 16000 + 1, dtype=np.float32)
        for regions in ([], [(5, 10), (60, 61)], [(0, 70)]):
            with self.subTest(regions=regions):
                backend = Mock()
                backend.decode.return_value = []
                run_longform(audio, backend, regions, LongFormConfig())
                chunks = [call.args[0] for call in backend.decode.call_args_list]
                self.assertTrue(all(0 < len(chunk) <= 25 * 16000 for chunk in chunks))
                np.testing.assert_array_equal(np.concatenate(chunks), audio)

    def test_retry_only_hard_chunks_and_context_reset(self):
        backend = Mock()
        backend.decode.side_effect = [[segment()], [segment(score=-2)], [segment()]]
        retry = Mock(return_value="đã sửa")
        config = LongFormConfig(rescore_hard=True, use_context=True, full_audio=False)
        result = run_longform(
            np.zeros(20 * 16000, np.float32),
            backend,
            [(0, 2), (3, 5), (15, 17)],
            config,
            retry=retry,
        )
        retry.assert_called_once()
        prompts = [
            call.kwargs["previous_text"] for call in backend.decode.call_args_list
        ]
        self.assertEqual(prompts, [None, "xin chào", None])
        self.assertTrue(result.chunks[1].retried)
        self.assertEqual(result.segments[1].text, "đã sửa")
        self.assertEqual(result.segments[1].timestamp_source, "chunk")
        self.assertEqual(result.chunks[1].issues, ["low_logprob"])

    def test_silence_empty_decode_and_retry_failure_are_visible(self):
        audio = np.zeros(4 * 16000, np.float32)
        backend = Mock()
        config = LongFormConfig(full_audio=False)
        self.assertEqual(run_longform(audio, backend, [], config).text, "")
        backend.decode.assert_not_called()
        backend.decode.return_value = []
        retry = Mock(side_effect=RuntimeError("private model path"))
        result = run_longform(
            audio, backend, [(1, 3)], LongFormConfig(rescore_hard=True), retry
        )
        self.assertEqual(result.chunks[0].issues, ["empty"])
        self.assertEqual(result.chunks[0].retry_status, "failed")
        self.assertNotIn("private", str(result.to_dict()))

    def test_invalid_waveforms_rejected(self):
        for audio in (np.zeros((2, 2)), np.array([np.nan]), np.array([])):
            with self.subTest(shape=audio.shape), self.assertRaises(ValueError):
                run_longform(audio, Mock(), [], LongFormConfig())

    def test_invalid_configuration_rejected(self):
        for kwargs in (
            {"max_chunk_seconds": 31},
            {"padding_seconds": -1},
            {"max_chunk_seconds": 2, "padding_seconds": 0.999999},
            {"context_words": 0},
            {"low_logprob": float("nan")},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                LongFormConfig(**kwargs)

    def test_repeated_text_clears_context_and_marks_review(self):
        backend = Mock()
        backend.decode.side_effect = [[segment("lặp " * 20)], [segment()]]
        result = run_longform(
            np.zeros(8 * 16000, np.float32),
            backend,
            [(0, 2), (3, 5)],
            LongFormConfig(use_context=True),
        )
        self.assertIn("repetition", result.chunks[0].issues)
        self.assertIsNone(backend.decode.call_args_list[1].kwargs["previous_text"])

    def test_invalid_vad_regions_and_bad_model_timestamps_rejected(self):
        audio = np.zeros(4 * 16000, np.float32)
        with self.assertRaises(ValueError):
            run_longform(audio, Mock(), [(2, 1)], LongFormConfig())
        backend = Mock()
        backend.decode.return_value = [Segment(0, float("nan"), "bad")]
        with self.assertRaisesRegex(ValueError, "timestamp"):
            run_longform(audio, backend, [(1, 3)], LongFormConfig())


class BackendSmoke(unittest.TestCase):
    def test_ct2_is_local_only_and_prompt_is_token_bounded(self):
        from phowhisper.longform import FasterWhisperBackend

        loader = Mock()
        model = loader.return_value
        model.hf_tokenizer.encode.return_value = SimpleNamespace(ids=list(range(100)))
        model.transcribe.return_value = (
            iter(
                [
                    SimpleNamespace(
                        start=0,
                        end=1,
                        text="xin chào",
                        avg_logprob=-0.2,
                        no_speech_prob=0.1,
                    )
                ]
            ),
            None,
        )
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict(
                sys.modules,
                {"faster_whisper": SimpleNamespace(WhisperModel=loader)},
            ),
        ):
            path = Path(directory)
            with self.assertRaises(FileNotFoundError):
                FasterWhisperBackend(path)
            loader.assert_not_called()
            for name in (
                "model.bin",
                "config.json",
                "tokenizer.json",
                "preprocessor_config.json",
            ):
                (path / name).touch()
            backend = FasterWhisperBackend(path)
            self.assertEqual(
                backend.decode(np.zeros(16000), "context")[0].text, "xin chào"
            )
        self.assertTrue(loader.call_args.kwargs["local_files_only"])
        options = model.transcribe.call_args.kwargs
        self.assertEqual(options["initial_prompt"], list(range(36, 100)))
        self.assertFalse(options["condition_on_previous_text"])
        self.assertFalse(options["vad_filter"])
        self.assertTrue(options["without_timestamps"])

    def test_public_api_vad_offsets_and_silence_do_not_load_asr(self):
        from phowhisper import longform

        audio = np.zeros(5 * 16000, np.float32)
        vad = Mock(return_value=[])
        modules = {
            "faster_whisper.audio": SimpleNamespace(
                decode_audio=Mock(return_value=audio)
            ),
            "faster_whisper.vad": SimpleNamespace(
                get_speech_timestamps=vad,
                VadOptions=lambda **kwargs: kwargs,
            ),
        }
        with (
            patch.dict(sys.modules, modules),
            patch.object(pipeline, "get_backend") as loader,
        ):
            config = LongFormConfig(full_audio=False)
            self.assertEqual(
                longform.transcribe_longform(audio, config=config).text, ""
            )
            loader.assert_not_called()
            vad.return_value = [{"start": 16000, "end": 48000}]
            loader.return_value.decode.return_value = [segment()]
            result = longform.transcribe_longform(Path("local.wav"), config=config)
            self.assertAlmostEqual(result.segments[0].start, 0.8)
            self.assertEqual(vad.call_args.args[1]["speech_pad_ms"], 0)
            with self.assertRaises(ValueError):
                longform.transcribe_longform(np.array([float("nan")]))
            self.assertEqual(vad.call_count, 2)

    def test_native_backend_is_disabled(self):
        from phowhisper import longform

        with self.assertRaisesRegex(ValueError, "Native.*disabled"):
            longform.transcribe_longform(np.zeros(16000), backend="native")

    def test_retry_prompt_limit_preserves_legacy_default(self):
        tokenizer = Mock()
        tokenizer.encode.return_value = list(range(500))
        model = SimpleNamespace(
            is_multilingual=True, num_languages=99, dims=SimpleNamespace(n_text_ctx=448)
        )
        with patch.object(
            rescorer.whisper.tokenizer, "get_tokenizer", return_value=tokenizer
        ):
            self.assertEqual(len(rescorer.previous_prompt("context", model)), 223)
            self.assertEqual(
                rescorer.previous_prompt("context", model, max_tokens=64),
                list(range(436, 500)),
            )

    def test_legacy_rescore_rejects_long_input_before_mel_computation(self):
        from phowhisper import rescorer

        with patch.object(rescorer.whisper, "log_mel_spectrogram") as mel:
            with self.assertRaisesRegex(ValueError, "30 seconds"):
                rescorer.extract_standard_mel(np.zeros(480001), Mock(device="cpu"))
            mel.assert_not_called()

    def test_strict_rescore_propagates_lm_failure(self):
        from phowhisper import rescorer
        import torch

        candidates = [
            {"text": "một", "avg_logprob": -1},
            {"text": "hai", "avg_logprob": -1.1},
        ]
        with (
            patch.object(
                rescorer, "extract_standard_mel", return_value=torch.zeros(2, 2)
            ),
            patch.object(
                rescorer,
                "NBestDecodingTask",
            ) as task,
            patch.object(rescorer, "get_lm_model", side_effect=RuntimeError("offline")),
        ):
            task.return_value.run_nbest.return_value = [candidates]
            with self.assertRaisesRegex(RuntimeError, "offline"):
                rescorer.rescore_audio(
                    "clip.wav",
                    Mock(device="cpu"),
                    confidence_threshold=None,
                    strict=True,
                )
            self.assertEqual(
                rescorer.rescore_audio(
                    "clip.wav", Mock(device="cpu"), confidence_threshold=None
                ),
                "một",
            )


class CliSmoke(unittest.TestCase):
    def test_json_output_is_private_and_existing_files_are_not_overwritten(self):
        import contextlib
        import io
        from phowhisper import longform, longform_cli

        result = longform.LongFormResult(2, [segment()], [], LongFormConfig())
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "audio.wav"
            audio.touch()
            output = Path(directory) / "result.json"
            argv = [
                "phowhisper-longform",
                "--audio",
                str(audio),
                "--output",
                str(output),
            ]
            with (
                patch.object(sys, "argv", argv),
                patch.object(
                    longform, "transcribe_longform", return_value=result
                ) as transcribe,
            ):
                longform_cli.main()
                self.assertEqual(json.loads(output.read_text())["text"], "xin chào")
                self.assertEqual(output.stat().st_mode & 0o777, 0o600)
                with (
                    contextlib.redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit),
                ):
                    longform_cli.main()
                transcribe.assert_called_once()


class ConversionSmoke(unittest.TestCase):
    def test_local_conversion_records_hashes_and_refuses_overwrite(self):
        from scripts.convert.convert_ct2 import convert, validate_source

        config = {
            "model_type": "whisper",
            "d_model": 768,
            "encoder_layers": 12,
            "decoder_layers": 12,
            "encoder_attention_heads": 12,
            "decoder_attention_heads": 12,
            "num_mel_bins": 80,
            "vocab_size": 51865,
            "max_source_positions": 1500,
            "max_target_positions": 448,
        }
        converter = Mock()

        def emit(path, **kwargs):
            root = Path(path)
            root.mkdir()
            for name in (
                "model.bin",
                "config.json",
                "tokenizer.json",
                "preprocessor_config.json",
            ):
                (root / name).write_text("fixture")

        converter.return_value.convert.side_effect = emit
        modules = {
            "ctranslate2": SimpleNamespace(__version__="fixture"),
            "ctranslate2.converters": SimpleNamespace(TransformersConverter=converter),
        }
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict(sys.modules, modules),
            patch.dict("os.environ"),
        ):
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "config.json").write_text(json.dumps(config))
            for name in (
                "tokenizer.json",
                "preprocessor_config.json",
                "model.safetensors",
            ):
                (source / name).write_text("fixture")
            output = convert(source, root / "ct2")
            record = json.loads((output / "conversion.json").read_text())
            self.assertEqual(len(record["source_files_sha256"]), 4)
            self.assertFalse(record["origin_verified"])
            with self.assertRaises(FileExistsError):
                convert(source, output)
            config["d_model"] = 512
            (source / "config.json").write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                validate_source(source)


if __name__ == "__main__":
    unittest.main()
