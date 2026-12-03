# Vietnamese data for long-recording tests

**English** · [Tiếng Việt](longform-datasets.vi.md)

## What we know

This is a shortlist based on public metadata, not a downloaded or tested dataset. See the [metadata audit](../../reports/dataset-metadata-review.md). No source has confirmed 10–20 everyday Vietnamese recordings of five to ten minutes with strong reference transcripts.

| Source | What fits | What still needs checking |
| --- | --- | --- |
| [YODAS2 `vi000`](https://huggingface.co/datasets/espnet/yodas2) | First choice. Video-level audio and time-aligned captions; 5,947 IDs are listed in the five-to-ten minute range. | Some captions are empty, sparse, or mixed-language. Check recording rights and caption coverage; do not treat captions as gold labels. |
| [ML4USpeech](https://huggingface.co/datasets/ML4USpeech/vietnamese-long-dataset) | Possible podcast or two-speaker source. | Duration metadata covers 95 of 159 WAVs. Labels, license, and real durations need review. |
| [VietMed](https://huggingface.co/datasets/leduckhai/VietMed) / [VietMed-Sum](https://huggingface.co/datasets/leduckhai/VietMed-Sum) | Optional medical test. | Short ASR utterances are not continuous recordings. Find originals with timing, permission, and consent. Text-only summaries are not ASR references. |

## Select data before running the model

- Aim for 15 recordings of five to ten minutes: six interviews, six podcasts/personal accounts, and three discussions. Include regional accents, noise, pauses, and changes of speaker. Use natural speech rather than mostly scripted material.
- Verify duration, topic, coverage, and rights before obtaining files. A YODAS2 internal ID is not necessarily a YouTube ID. `vi000` uses user captions; `vi100` and above can be automatic. Do not run unreviewed `trust_remote_code` or download a full shard for a small test.
- Keep whole recordings, speakers, or verified channels separate between dev and test. Start with five dev and ten test recordings. Do not choose samples based on ASR results.
- Have listeners review text, especially names, numbers, negation, and VAD boundaries. Record source/revision, rights, actual duration, offset, SHA-256, reference, and review status.
- Consent-based recordings in the target domain are better than forced use of medical data. Do not join short unrelated clips and call that the main long-form benchmark. The [VietMed100 CT2 result](../../reports/ct2-vietmed100-20261116.md) is a separate short-clip test.

## Source detail and rights

- YODAS2 metadata revision: `631fc446cb1a41ee93a1d390a167c6e08c2597a3`; card lists CC BY 3.0. Check each recording and attribution before distribution.
- ML4USpeech metadata revision: `bc9570b5d6ae5927b55aea76b77ae098d7b2b423`; no clear license in the checked card. Ask the owners about use and labels.
- VietMed lists MIT; a [text-only VietMed-Sum copy](https://huggingface.co/datasets/knguyennguyen/vietmed-sum) lists Apache 2.0. This does not establish medical recording or privacy rights.
