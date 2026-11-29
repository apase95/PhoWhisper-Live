"""Rank beam candidates with a local GPT-2 snapshot.

The acoustic gate can return top-1 before loading the LM. Scores select an
existing candidate, not a new sentence, and may not improve accuracy.
Accept at most one Mel window. Use OpenAI Whisper's internal decoding API.
"""

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import torch
import whisper

from phowhisper.text.normalization import normalize_vietnamese

logger = logging.getLogger(__name__)

# Default locked parameters from 5-fold cross-validation on Dev 250
DEFAULT_LM_MODEL = "NlpHUST/gpt2-vietnamese"
DEFAULT_ALPHA_GPT2 = 0.200
DEFAULT_BETA_GPT2 = -0.020
DEFAULT_GAMMA_GPT2 = -0.20

# Default confidence threshold for dynamic gating (skip LM when acoustic avg_lp >= threshold)
DEFAULT_CONFIDENCE_THRESHOLD = -0.020


def extract_standard_mel(
    audio_input: str | Path | np.ndarray, model: whisper.Whisper
) -> torch.Tensor:
    """Load a path or waveform and pad one Mel window; reject longer inputs.

    Use the model's Mel band count and device. Use float16 on the model's
    CUDA device, otherwise float32. Do not silently drop later windows.
    """
    if isinstance(audio_input, (str, Path)):
        audio = whisper.load_audio(str(audio_input))
    else:
        audio = audio_input

    audio = np.asarray(audio)
    if audio.ndim != 1 or audio.size == 0 or not np.isfinite(audio).all():
        raise ValueError("Expected nonempty finite mono audio")
    if len(audio) > whisper.audio.N_SAMPLES:
        raise ValueError(
            "Rescoring accepts at most 30 seconds; use transcribe_longform"
        )

    dtype = torch.float16 if str(model.device).startswith("cuda") else torch.float32
    mel_full = whisper.log_mel_spectrogram(
        audio, model.dims.n_mels, padding=whisper.audio.N_SAMPLES
    )
    content_frames = mel_full.shape[-1] - whisper.audio.N_FRAMES
    segment_size = min(whisper.audio.N_FRAMES, max(0, content_frames))
    mel_segment = mel_full[:, 0:segment_size]
    return (
        whisper.pad_or_trim(mel_segment, whisper.audio.N_FRAMES)
        .to(model.device)
        .to(dtype)
    )


class NBestDecodingTask(whisper.decoding.DecodingTask):
    """Collect beam candidates instead of a single decoding result."""

    def run_nbest(self, mel: torch.Tensor) -> list[list[dict[str, Any]]]:
        """Decode a Mel batch and return candidates for each audio item.

        Include text, tokens, total logprob, and logprob per token plus one.
        Rank from 1 by descending total logprob. Reset the decoder first.
        """
        self.decoder.reset()
        tokenizer = self.tokenizer
        n_audio = mel.shape[0]

        audio_features = self._get_audio_features(mel)
        tokens = torch.tensor([self.initial_tokens]).repeat(n_audio, 1)
        tokens = tokens.repeat_interleave(self.n_group, dim=0).to(audio_features.device)

        tokens, sum_logprobs, _ = self._main_loop(audio_features, tokens)

        tokens = tokens.reshape(n_audio, self.n_group, -1)
        sum_logprobs = sum_logprobs.reshape(n_audio, self.n_group)

        tokens, sum_logprobs = self.decoder.finalize(tokens, sum_logprobs)

        results: list[list[dict[str, Any]]] = []
        for a_idx in range(n_audio):
            cands: list[dict[str, Any]] = []
            for t_seq, lp in zip(tokens[a_idx], sum_logprobs[a_idx]):
                eot_matches = (t_seq == tokenizer.eot).nonzero()
                eot_idx = (
                    eot_matches[0, 0].item() if len(eot_matches) > 0 else len(t_seq)
                )
                cand_tokens = t_seq[self.sample_begin : eot_idx].tolist()
                text = tokenizer.decode(cand_tokens).strip()
                sum_lp = float(lp.item() if hasattr(lp, "item") else lp)
                avg_lp = float(sum_lp / (len(cand_tokens) + 1))
                cands.append(
                    {
                        "text": text,
                        "tokens": cand_tokens,
                        "sum_logprob": sum_lp,
                        "avg_logprob": avg_lp,
                    }
                )
            cands.sort(key=lambda x: x["sum_logprob"], reverse=True)
            for r_idx, c in enumerate(cands, start=1):
                c["rank"] = r_idx
            results.append(cands)
        return results


@lru_cache(maxsize=2)
def get_lm_model(model_name: str = DEFAULT_LM_MODEL) -> tuple[Any, Any]:
    """Load and cache up to two local GPT-2 model/tokenizer pairs.

    Require a GPT-2 config and local files only; never download weights.
    Set evaluation mode and use CPU unless PHOWHISPER_DEVICE overrides it.
    Import and load errors reach rescore_audio for its top-1 fallback.
    """
    try:
        from transformers import (
            AutoConfig,
            AutoModelForCausalLM,
            AutoTokenizer,
        )
    except ImportError as exc:
        raise ImportError(
            "Transformers is required for LM rescoring. "
            "Install it via `pip install transformers`."
        ) from exc

    device = os.environ.get("PHOWHISPER_DEVICE", "cpu")
    model_name = os.environ.get("PHOWHISPER_GPT2_PATH", model_name)
    if not Path(model_name).is_dir():
        raise FileNotFoundError("Set PHOWHISPER_GPT2_PATH to a local model snapshot")
    config = AutoConfig.from_pretrained(model_name, local_files_only=True)
    if config.model_type != "gpt2":
        raise ValueError("Only GPT-2 rescoring is supported")
    tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(model_name, local_files_only=True).to(
        device
    )
    model.eval()
    return model, tokenizer


def previous_prompt(text, model, max_tokens=None):
    """Tail of accepted previous text, within Whisper's half-context prompt budget."""
    if not text or not text.strip():
        return None
    tokenizer = whisper.tokenizer.get_tokenizer(
        model.is_multilingual,
        num_languages=model.num_languages,
        language="vi",
        task="transcribe",
    )
    budget = max(0, model.dims.n_text_ctx // 2 - 1)
    if max_tokens is not None:
        if not isinstance(max_tokens, int) or max_tokens < 1:
            raise ValueError("max_tokens must be a positive integer")
        budget = min(budget, max_tokens)
    return tokenizer.encode(" " + text.strip())[-budget:] if budget else None


def rescore_audio(
    audio_input: str | Path | np.ndarray,
    whisper_model: whisper.Whisper,
    lm_model_name: str = DEFAULT_LM_MODEL,
    beam_size: int = 5,
    alpha: float | None = None,
    beta: float | None = None,
    gamma: float | None = None,
    confidence_threshold: float | None = DEFAULT_CONFIDENCE_THRESHOLD,
    previous_text: str | None = None,
    strict: bool = False,
    prompt_max_tokens: int | None = None,
) -> str:
    """Select candidate text from one audio window with beam size 5 by default.

    Return empty text for no candidates. Return a single candidate or a
    confident top-1 without loading the LM. None disables the confidence gate.
    Default alpha/beta/gamma values are 0.200/-0.020/-0.20 for GPT-2.

    Score = avg_logprob + alpha * LM score + beta * normalized word count.
    Replace top-1 only for a higher score and an acoustic gap >= gamma.
    Normalize for scoring only; return original text with whitespace trimmed.
    LM or selection errors log a warning and return top-1. Mel extraction
    and beam search errors reach the caller. Reject inputs longer than 30 seconds.
    strict=True propagates LM errors so long-form retry can record failure.
    """
    if alpha is None:
        alpha = DEFAULT_ALPHA_GPT2
    if beta is None:
        beta = DEFAULT_BETA_GPT2
    if gamma is None:
        gamma = DEFAULT_GAMMA_GPT2

    mel = extract_standard_mel(audio_input, whisper_model)
    use_fp16 = str(whisper_model.device).startswith("cuda")

    options = whisper.DecodingOptions(
        language="vi",
        task="transcribe",
        beam_size=beam_size,
        without_timestamps=True,
        fp16=use_fp16,
        prompt=previous_prompt(
            previous_text, whisper_model, max_tokens=prompt_max_tokens
        ),
    )
    task = NBestDecodingTask(whisper_model, options)

    with torch.no_grad():
        cands = task.run_nbest(mel.unsqueeze(0))[0]

    if not cands:
        return ""

    top1 = cands[0]
    if len(cands) <= 1:
        return top1["text"].strip()

    # Dynamic Acoustic Confidence Gating: skip LM rescoring if Whisper Top-1 is highly confident
    if confidence_threshold is not None and top1["avg_logprob"] >= confidence_threshold:
        logger.debug(
            "Acoustic confidence %.4f >= threshold %.4f, skipping LM rescoring.",
            top1["avg_logprob"],
            confidence_threshold,
        )
        return top1["text"].strip()

    try:
        lm_model, lm_tokenizer = get_lm_model(lm_model_name)
        device = next(lm_model.parameters()).device

        # GPT-2 scores normalized text with negative causal LM loss.
        for c in cands:
            c["normalized_text"] = normalize_vietnamese(c["text"])
            if not c["normalized_text"]:
                c["lm_logprob_per_token"] = -20.0
                continue
            inp = lm_tokenizer.encode(c["normalized_text"], return_tensors="pt").to(
                device
            )
            with torch.no_grad():
                loss = lm_model(inp, labels=inp).loss
                c["lm_logprob_per_token"] = -float(loss.item())

        top1_ac = top1["avg_logprob"]
        best_cand = top1
        best_score = (
            top1_ac
            + alpha * top1.get("lm_logprob_per_token", 0.0)
            + beta * len(top1["normalized_text"].split())
        )

        for c in cands[1:]:
            score = (
                c["avg_logprob"]
                + alpha * c.get("lm_logprob_per_token", 0.0)
                + beta * len(c["normalized_text"].split())
            )
            if score > best_score and (c["avg_logprob"] - top1_ac) >= gamma:
                best_score = score
                best_cand = c

        return best_cand["text"].strip()

    except Exception as exc:
        if strict:
            raise
        logger.warning("Rescoring failed, falling back to top-1 ASR output: %s", exc)
        return top1["text"].strip()
