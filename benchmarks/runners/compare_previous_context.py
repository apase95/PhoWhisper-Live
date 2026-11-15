"""Matched full-file fast and sequential 28s rescoring context experiment."""
import argparse
import difflib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from benchmarks.runners import compare_personal_small as shared


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--worker', choices=('fast-off', 'fast-on', 'rescore-off', 'rescore-on'))
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', OMP_NUM_THREADS='4')
    checkpoint = Path('models/phowhisper-small.pt').resolve()
    output = args.output_dir.resolve()
    if args.worker:
        mode, flag = args.worker.split('-')
        shared.worker(mode, output, args.audio, checkpoint, context=flag == 'on')
        return
    output.mkdir(exist_ok=False)
    shared.validate_checkpoint(checkpoint)
    import whisper
    from benchmarks.runners import compare_vietmed_modes as pinned
    sources = list(pinned.SOURCE) + [__file__, shared.__file__, str(checkpoint),
        str(checkpoint)+'.provenance.json', str(args.audio.resolve())]
    sources += [str(p) for p in pinned.LM_PATH.iterdir() if p.is_file()]
    hashes = {p: shared.sha(p) for p in sources}
    start = time.perf_counter()
    audio = whisper.load_audio(str(args.audio))
    decode_seconds = time.perf_counter()-start
    segments = shared.write_segments(audio, output)
    manifest = dict(audio_path=str(args.audio.resolve()), input_sha256=shared.sha(args.audio),
        decoded_samples=len(audio), decoded_seconds=len(audio)/16000, segments=segments)
    shared.save(output/'manifest.json', manifest)
    results = {}
    for cell in ('fast-off', 'fast-on', 'rescore-off', 'rescore-on'):
        folder = output/cell
        folder.mkdir()
        shared.save(folder/'manifest.json', manifest)
        subprocess.run([sys.executable, '-m', 'benchmarks.runners.compare_previous_context',
            '--audio', str(args.audio.resolve()), '--output-dir', str(folder), '--worker', cell], check=True)
        name = 'small-fast' if cell.startswith('fast') else 'small-rescoring'
        results[cell] = json.loads((folder/(name+'.summary.json')).read_text())
    changes = {}
    for mode in ('fast', 'rescore'):
        a, b = (results[mode+'-'+flag]['transcript'] for flag in ('off', 'on'))
        operations = list(difflib.SequenceMatcher(None, a.split(), b.split(), autojunk=False).get_opcodes())
        changes[mode] = dict(before_words=len(a.split()), after_words=len(b.split()),
            changed_spans=sum(tag != 'equal' for tag, *_ in operations),
            identical=a == b)
        (output/(mode+'.diff.txt')).write_text('\n'.join(difflib.unified_diff(
            a.split(), b.split(), fromfile='off', tofile='on')), encoding='utf-8')
    after = {p: shared.sha(p) for p in sources}
    if hashes != after:
        raise ValueError('Input/source mutation')
    shared.save(output/'comparison.json', dict(results=results, changes=changes,
        before=hashes, after=after, aac_decode_seconds=decode_seconds,
        lm_revision=pinned.LM_REVISION, wer=None, cer=None))


if __name__ == '__main__':
    main()
