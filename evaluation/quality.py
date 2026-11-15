"""Corpus WER/CER over JSONL reference/hypothesis pairs; NFC and whitespace only."""

import argparse
import json
import unicodedata
from pathlib import Path


def distance(reference, hypothesis):
    row = list(range(len(hypothesis) + 1))
    for i, ref in enumerate(reference, 1):
        new = [i]
        for j, hyp in enumerate(hypothesis, 1):
            new.append(min(new[-1] + 1, row[j] + 1, row[j - 1] + (ref != hyp)))
        row = new
    return row[-1]


def evaluate(rows):
    words = chars = word_errors = char_errors = count = 0
    for row in rows:
        pair = []
        for key in ("reference", "hypothesis"):
            text = row[key]
            if not isinstance(text, str):
                raise ValueError("Transcripts must be strings")
            pair.append(" ".join(unicodedata.normalize("NFC", text).split()))
        ref, hyp = pair
        if not ref:
            raise ValueError("Empty references are not supported")
        words += len(ref.split())
        chars += len(ref.replace(" ", ""))
        word_errors += distance(ref.split(), hyp.split())
        char_errors += distance(ref.replace(" ", ""), hyp.replace(" ", ""))
        count += 1
    if not count:
        raise ValueError("At least one pair is required")
    return {
        "samples": count,
        "wer": word_errors / words,
        "cer": char_errors / chars,
        "normalization": "NFC + collapsed whitespace; CER excludes spaces; case/punctuation retained",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path, help="JSONL reference/hypothesis pairs")
    args = parser.parse_args()
    with args.pairs.open(encoding="utf-8") as source:
        print(
            json.dumps(
                evaluate(json.loads(line) for line in source if line.strip()),
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
