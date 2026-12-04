# Live MVP rehearsal checklist — not a release

The existing v0.2 CT2 upload baseline is unchanged. This checklist prepares issue #8; it does not approve a Live tag, AWS apply, or invitations. No manual listening score was requested for this engineering round.

## Run the local demo from a clean checkout

1. Install locked test/UI dependencies as described in [local development](live-local.md). Get the approved local PhoWhisper-small CT2 artifact out of band; keep it and any private audio out of Git. Start the loopback service and open the static app in Chrome.
2. For a reproducible long-audio smoke, use the local benchmark manifest without redistributing audio:

   ```sh
   PYTHONPATH=src:. python -m benchmarks.prepare_live_fleurs \
     data/benchmark/long-audio/manifest.json /tmp/live-fleurs-rehearsal
   npm --prefix web run test:e2e -- /tmp/live-fleurs-rehearsal/joined-mic.wav \
     "$(jq -r .stop_at_pcm_seconds /tmp/live-fleurs-rehearsal/provenance.json)" /tmp/live-fleurs-chrome
   ```

   Then run replay with the generated `manifest.json` and the same artifact for `--concurrency 1` and `--concurrency 2`. Reports and screenshots can contain derived data; keep them local. Missing events, transport errors and long-session cutoffs should fail inspection even if the web build is green.
3. Validate [AWS foundation](deployment/live-aws-rehearsal.md) without credentials and review the [Singapore estimate](deployment/live-aws-cost.md). No state bucket, account role, or cloud endpoint is bootstrapped by running local tests.

## Evidence and go/no-go

- [x] Local Chrome E2E: three FLEURS recordings (29.94, 29.28 and 28.32 s) joined with silence into a 95.54 s fixture. The browser sent 95.24 s PCM, displayed 23 finals and completed after Stop. First PCM → visible first partial was 5.60 s, and Stop → visible completed was 4.08 s. These clocks are not speech onset/end latency.
- [x] Local replay kept the source hashes, references and CT2 decode settings fixed. At concurrency 1, all three completed; WER/CER offline 22.70%/13.25% and Live 25.15%/14.44%. During the initial concurrency 2 run one of three transactions closed without completion; pooled Live WER/CER 38.65%/34.17% includes its missing transcript. This is not a clean estimate of accuracy loss among successful sessions. The repeat at concurrency 2 completed 3/3 with the same quality as concurrency 1, but missed one partial; the initial transport failure did not reproduce. Sampling the actual Python process in the repeat gave about 854 MiB peak RSS; the earlier Docker init sample was invalid for capacity sizing.
- [ ] Accuracy: segment-boundary errors and no human reference audit for the three FLEURS samples. Freeze a larger set, keep failures separate, label unclear speech independent of model output, and rerun the comparison. See #6/#10.
- [ ] Latency: map independent onset/end labels to visible Chrome text and report missing drafts, p50/p95 and drain failures at two concurrent sessions. Do not substitute first PCM or Stop clocks for the #9 gates.
- [ ] Real cloud plan and authenticated browser/backend still pending; no pilot, load, or actual spend evidence. See #7/#9.

**No-go for a tagged MVP or public pilot.** If local Live misbehaves, stop the local service/container, leave upload/Gradio alone, and use the existing v0.2 CT2 upload snapshot. A future cloud rollback must stop invitations, drain WSS, revert the static artifact and task digest to the previous approved versions, then remove metered infrastructure in the agreed shutdown window. Cloud rollback has not been exercised.

## Next engineering decisions

1. **Accuracy:** first measure segmentation errors separately from model errors on the same PCM and frozen references. Add source-level counts and named categories (boundary insertions/deletions, numbers, accents, noise); compare one change at a time to VAD hangover, pre-roll, and hard-split overlap/deduplication. Do not promote a new checkpoint based on three clips or on failed sessions counted as empty transcripts.
2. **Latency:** add monotonic measurements for VAD onset/end, decode queue wait, CT2 runtime, send, and Chrome rendering. At one and two simultaneous sessions track missing partial/final and drain outcomes before changing cadence or adding a worker. Use independent speech timestamps for the published p95; compare one optimization at a time and report its cost/quality trade-off.
