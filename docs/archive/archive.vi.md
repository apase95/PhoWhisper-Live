# Lưu trữ mã và tài liệu lịch sử

[English](archive.md) · **Tiếng Việt**

## Khôi phục để đối chiếu

- Revision lưu trữ: `a04fc72`. Mã cũ nằm trong lịch sử Git, không phải package song song. Lệnh cũ cần đúng môi trường tại revision đó; tài liệu này không chạy lại phép đo.
- Xem một tệp: `git show a04fc72:path/to/file`.
- Liệt kê thư mục: `git ls-tree -r --name-only a04fc72 -- benchmarks/runners benchmarks/audits tools`.

## Snapshot trước khi chuyển hướng Live

- [Release v0.1](https://github.com/apase95/PhoWhisper-Live/releases/tag/v0.1) giữ rescoring GPT-2, bộ điều khiển decode thử nghiệm và script kích hoạt `.pt`. Checkout tag để chạy lại; không cài các công cụ đó vào runtime Live.
- [Thiết kế upload batch 5 phút](../deployment/diagrams/README.vi.md#cấu-hình-beta-cho-upload) được giữ để tham khảo, không nằm trong lộ trình Live.

## Báo cáo và quyết định

| Tài liệu | Chủ đề |
| --- | --- |
| [So sánh base và small](phowhisper-small-evaluation.vi.md) | Giao thức và tiêu chí chọn model |
| [So sánh chế độ small](comparison.vi.md) · [VietMed100](vietmed-mode-comparison.vi.md) | Public fast và GPT-2 rescoring lịch sử |
| [Kích hoạt small](model-migration-small.vi.md) · [Nhật ký tối ưu](upgrade.vi.md) | Quyết định chuyển model và các thử nghiệm native trước CT2 |

## Đường dẫn gốc

Danh sách trong `{}` chỉ liệt kê tên, không phải lệnh cần chạy.

- `benchmarks/run.py`.
- `benchmarks/runners/{__init__,benchmark_dynamic_gating,benchmark_phobert,compare_model_sizes,compare_personal_small,compare_previous_context,compare_small_modes,compare_vietmed_modes,execute_staged_fleurs60,generate_dev_nbest,gpt2_optimization,long_audio_benchmark,nbest_ranking,personal_vietmed_compare,rescore_eval,run_authorized_benchmark_smoke,run_fleurs_holdout,section23_benchmark,validate_holdout_pipeline,vietmed100_experiment,vietmed_local}.py`.
- `benchmarks/audits/{__init__,analyze_matched_rescoring,audit_gpt2_errors,audit_holdout_deletions,audit_personal_vietmed_compare,diagnose_general_cached,reevaluate_numeric_metrics}.py`.
- `tools/{analyze_matched_rescoring,audit_gpt2_errors,audit_holdout_deletions,audit_personal_vietmed_compare,benchmark_dynamic_gating,benchmark_phobert,check_benchmark_environment,convert_phowhisper,correct_fleurs_sources,curate_fleurs_general,diagnose_general_cached,download_viet_bud500_subset,execute_staged_fleurs60,generate_dev_nbest,gpt2_optimization,human_reference_review,long_audio_benchmark,nbest_ranking,normalize_benchmark_references,personal_vietmed_compare,reevaluate_numeric_metrics,rescore_eval,run_authorized_benchmark_smoke,run_fleurs_holdout,section23_benchmark,validate_holdout_pipeline,vietmed100_experiment,vietmed100_train,vietmed_local}.py`.
- `src/{__init__,app,audio_utils,check_environment,inference,rescorer}.py`.
  `app/web/app.py` cũ dùng Gradio, không phải Streamlit. Bản đang hỗ trợ nằm ở `app.web`; xem [giao diện cục bộ](../guides/local-app.vi.md).
- `scripts/data/{correct_fleurs_sources,curate_fleurs_general,human_reference_review}.py`: mã cũ để sửa nguồn, tuyển dữ liệu, đánh giá cache và hiệu đính. Manifest và chú thích đã duyệt vẫn còn.
- `scripts/env/check_benchmark_environment.py`: kiểm kê môi trường cũ, không dùng để kiểm tra môi trường hiện tại.
- `configs/evaluations/{phowhisper-base-small-vietbud500,phowhisper-small-public-modes-vietbud500,vietmed100-base-small-modes}.json`.
- `configs/experiments/personal-vietmed-20261104T035943Z/{current-long-beam15,original-production}.json`.
- `temp_session_kaggle/{session1,session2}.ipynb`, and `temp_session_kaggle/{phowhisper2-before-smoke10,phowhisper2-smoke10}/{kernel-metadata.json,phowhisper2.ipynb}`, and `temp_session_kaggle/phowhisper3-setup/{kernel-metadata.json,phowhisper3.ipynb}`.
- `training/kaggle/` mã sinh notebook và mã train, kiểm thử cài đặt, metadata chạy và tài liệu; `kaggle_training/__init__.py`; `training/local/vietmed100_train.py`; `training/relocation_smoke.py` (đã thay bằng luồng huấn luyện cục bộ).

## Kiểm thử đã ngừng dùng

`tests/regressions/test_{fleurs_general,fleurs_holdout,fleurs_source_correction,general_cached_diagnosis,gpt2_error_audit,gpt2_optimization,holdout_deletion_audit,human_reference_review,long_audio_smoke,matched_rescoring,nbest_ranker_smoke,numeric_metrics,personal_vietmed_compare,pipeline_parity,review_package,section23_smoke,vietmed100,vietmed100_train,vietmed_local}.py`,
`tests/unit/test_{benchmark,model_size_comparison,personal_small,relocation_smoke,small_public_modes,vietmed_mode_comparison}.py`,
và `tests/integration/test_{dynamic_gating,gpt2_prefix_smoke}.py`.
- Những bài thử trên bao phủ đánh giá/lưu kết quả lịch sử, không phải runtime hiện tại. Kiểm thử chuyển model, suy luận, kích hoạt và chuẩn hóa đã chuyển sang module chính thức. Kiểm thử đánh giá và huấn luyện cục bộ vẫn được duy trì.
- `tests/unit/test_app.py` kiểm thử Gradio đã khôi phục. Các kiểm thử regression về ngữ cảnh và GPT-2 còn lại không phụ thuộc runner đã bỏ.

## Phần còn dùng và quyền riêng tư

| Nhóm | Đường dẫn |
| --- | --- |
| Runtime / đánh giá | `phowhisper.*`, `evaluation.quality` |
| Chuẩn bị dữ liệu | `scripts/data/download_viet_bud500_subset.py`, `scripts/data/normalize_benchmark_references.py` (chỉ văn bản; không bảo đảm chất lượng audio/đánh giá) |
| Công cụ | `scripts/convert/convert_phowhisper.py` (đối chứng native ngoại tuyến), `scripts/env/check_environment.py` |
| Tiện ích benchmark | `benchmarks/metrics.py`, `benchmarks/checkpoints.py` |

- Khôi phục `requirements-benchmark.txt` và `requirements-benchmark-effective.lock` theo revision lưu trữ nếu cần môi trường cũ.
- Báo cáo, cấu hình, chú thích, manifest, audio riêng và checkpoint lịch sử không bị viết lại. `temp_session_kaggle/**/previous-output` chỉ giữ cục bộ, đã bỏ khỏi Git index và thêm quy tắc ignore. Không stage hoặc xuất bản báo cáo chưa theo dõi chứa dữ liệu riêng.
