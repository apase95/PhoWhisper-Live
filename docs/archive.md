# Retired research and compatibility surfaces

Archive base revision: `a04fc72`. Source is retained in Git history, not as a
second importable legacy package. To inspect a retired file without restoring an
active command, use `git show a04fc72:path/to/file`. For directory inventories use
`git ls-tree -r --name-only a04fc72 -- benchmarks/runners benchmarks/audits tools`.
Old commands require their historical environments and are not supported by the
current installation. No historical measurements were rerun by this cleanup.

## Original paths

- `benchmarks/run.py`.
- `benchmarks/runners/{__init__,benchmark_dynamic_gating,benchmark_phobert,compare_model_sizes,compare_personal_small,compare_previous_context,compare_small_modes,compare_vietmed_modes,execute_staged_fleurs60,generate_dev_nbest,gpt2_optimization,long_audio_benchmark,nbest_ranking,personal_vietmed_compare,rescore_eval,run_authorized_benchmark_smoke,run_fleurs_holdout,section23_benchmark,validate_holdout_pipeline,vietmed100_experiment,vietmed_local}.py`.
- `benchmarks/audits/{__init__,analyze_matched_rescoring,audit_gpt2_errors,audit_holdout_deletions,audit_personal_vietmed_compare,diagnose_general_cached,reevaluate_numeric_metrics}.py`.
- `tools/{analyze_matched_rescoring,audit_gpt2_errors,audit_holdout_deletions,audit_personal_vietmed_compare,benchmark_dynamic_gating,benchmark_phobert,check_benchmark_environment,convert_phowhisper,correct_fleurs_sources,curate_fleurs_general,diagnose_general_cached,download_viet_bud500_subset,execute_staged_fleurs60,generate_dev_nbest,gpt2_optimization,human_reference_review,long_audio_benchmark,nbest_ranking,normalize_benchmark_references,personal_vietmed_compare,reevaluate_numeric_metrics,rescore_eval,run_authorized_benchmark_smoke,run_fleurs_holdout,section23_benchmark,validate_holdout_pipeline,vietmed100_experiment,vietmed100_train,vietmed_local}.py`.
- `src/{__init__,app,audio_utils,check_environment,inference,rescorer}.py`.
  The historical `app/web/app.py` was Gradio, not Streamlit. A maintained optional
  Gradio UI is now restored under `app.web`; see [local app](local-app.md).
- `scripts/data/{correct_fleurs_sources,curate_fleurs_general,human_reference_review}.py`: historical source correction, curation, cached evaluation and human-review/report workflows. Local manifests and reviewed normalization annotations remain; no experiment framework was extracted.
- `scripts/env/check_benchmark_environment.py`: captured bridge-environment audit, not a current environment validator.
- `configs/evaluations/{phowhisper-base-small-vietbud500,phowhisper-small-public-modes-vietbud500,vietmed100-base-small-modes}.json`.
- `configs/experiments/personal-vietmed-20261104T035943Z/{current-long-beam15,original-production}.json`.
- `temp_session_kaggle/{session1,session2}.ipynb`, and `temp_session_kaggle/{phowhisper2-before-smoke10,phowhisper2-smoke10}/{kernel-metadata.json,phowhisper2.ipynb}`, and `temp_session_kaggle/phowhisper3-setup/{kernel-metadata.json,phowhisper3.ipynb}`.
- `training/kaggle/` builders, generated training sources, notebooks setup tests, launch metadata and documentation; `kaggle_training/__init__.py`; `training/local/vietmed100_train.py`; `training/relocation_smoke.py` (retired by local-training migration).

Brace lists above enumerate original paths, not shell commands to run.

## Tests and replacements

Dedicated experiment tests were retired with their implementations:
`tests/regressions/test_{fleurs_general,fleurs_holdout,fleurs_source_correction,general_cached_diagnosis,gpt2_error_audit,gpt2_optimization,holdout_deletion_audit,human_reference_review,long_audio_smoke,matched_rescoring,nbest_ranker_smoke,numeric_metrics,personal_vietmed_compare,pipeline_parity,review_package,section23_smoke,vietmed100,vietmed100_train,vietmed_local}.py`,
`tests/unit/test_{benchmark,model_size_comparison,personal_small,relocation_smoke,small_public_modes,vietmed_mode_comparison}.py`,
and `tests/integration/test_{dynamic_gating,gpt2_prefix_smoke}.py`.
These cover retired cached evaluation, sealing, ranking, audits and historical
protocols, not retained production behavior. Useful conversion, inference,
activation and reference-normalization tests now use canonical modules. Structural
smokes require canonical entrypoints instead of forwarding-wrapper identity.
Supported evaluation and local-training tests are maintained separately.
`tests/unit/test_app.py` now covers the restored local Gradio UI with canonical imports.
Previous-context and GPT-2 rescoring regression tests remain for retained runtime
behavior; they do not depend on the retired experiment runners.

## Retained surface and privacy

- Core imports: `phowhisper.*`; evaluation: `evaluation.quality`.
- Data preparation: `scripts/data/download_viet_bud500_subset.py` and
  `scripts/data/normalize_benchmark_references.py` (text-only; no audio/evaluation guarantee).
- Conversion: `scripts/convert/convert_phowhisper.py`; activation:
  `scripts/models/activate_small.py`; current environment checks:
  `scripts/env/check_environment.py`.
- `benchmarks/metrics.py` and `benchmarks/checkpoints.py` remain useful helpers.

Historical reports, outputs/config-snapshots, review packages, annotations,
manifests, private audio and model/checkpoint files are not deleted or rewritten.
Historical `requirements-benchmark.txt` and `requirements-benchmark-effective.lock`
are retired with their experiment environment; recover them at the archive revision.
`temp_session_kaggle/**/previous-output` results are preserved locally and removed
from the current Git index, with ignore rules to prevent re-publication.
Private untracked reports must never be staged or published.
