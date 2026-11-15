"""Separate final test evaluation of a frozen best artifact; never selects weights."""

import argparse
import json
from pathlib import Path

from training.local.data import AudioDataset, assert_disjoint, digest, load_manifest
from training.local.train import dependencies, load_model


def run(args):
    run_dir = args.run.resolve()
    provenance = json.loads((run_dir / "run.json").read_text())
    selection = json.loads((run_dir / "selection.json").read_text())
    rows = load_manifest(args.test)
    assert_disjoint(rows, provenance["train"] + provenance["validation"])
    if args.output.exists():
        raise ValueError("Evaluation output already exists")
    torch, hf = dependencies()
    hf.set_seed(provenance["seed"])
    model, processor = load_model(selection["artifact"], args.device, (torch, hf))
    model.eval()
    dataset = AudioDataset(rows, processor)
    hypotheses = []
    with torch.no_grad():
        for index in range(len(dataset)):
            item = dataset[index]
            features = torch.tensor(item["input_features"]).unsqueeze(0).to(args.device)
            tokens = model.generate(
                features, language="vi", task="transcribe", do_sample=False
            )
            hypotheses.extend(processor.batch_decode(tokens, skip_special_tokens=True))
    from jiwer import cer, wer

    references = [r["reference"] for r in rows]
    report = dict(
        split="test",
        manifest_sha256=digest(args.test),
        selection=selection,
        normalization="raw reference/hypothesis; jiwer default transforms",
        wer=wer(references, hypotheses),
        cer=cer(references, hypotheses),
        predictions=[
            dict(id=r["id"], reference=r["reference"], hypothesis=h)
            for r, h in zip(rows, hypotheses)
        ],
    )
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "test", "output"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = p.parse_args(argv)
    try:
        run(args)
    except (ValueError, OSError, ImportError) as exc:
        p.exit(2, f"Evaluation failed: {exc}\n")


if __name__ == "__main__":
    main()
