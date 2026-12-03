# Đánh giá base và small chính thức, không rescoring

[English](phowhisper-small-evaluation.md) · **Tiếng Việt**

> Đây là giao thức lịch sử ở `a04fc72`, không phải hướng dẫn triển khai CT2. Xem [cách khôi phục mã](archive.vi.md).

## Quyết định và kết quả

| Mốc | Kết luận |
| --- | --- |
| 2026-11-09 | Chạy pilot 2, dev 250 và holdout 500. Giữ base vì không đạt tiêu chí, không phải vì hoãn đánh giá. |
| Holdout 500 | WER 10,8155255% → 9,4853903%; CER 6,2704875% → 6,4872581%. CI WER ghép cặp hai phía 95% là [-2,75725059; +0,04330839] điểm phần trăm, chứa 0. Giá trị p một phía 0,0295 không thay tiêu chí CI. |
| 2026-11-10 | Người dùng [chọn small native](model-migration-small.vi.md) sau đánh giá định tính và phép đo bổ sung; không đảo kết luận của ngày 09. |

[Báo cáo phép đo](../../reports/phowhisper-base-small-vietbud500-20261109.md) · Cấu hình lịch sử: `git show a04fc72:configs/evaluations/phowhisper-base-small-vietbud500.json`.

## Giao thức cố định

- Seed 42, nhận dạng tiếng Việt, nhiệt độ 0 không fallback, `beam_size=None`, `best_of=None`. Không timestamp, ngữ cảnh, rescoring, đệm hay giãn âm; chỉ dùng FP16 trên CUDA. Không điều chỉnh bằng holdout.
- Giữ dấu tiếng Việt và chữ số. WER/CER là tỉ lệ toàn tập. Bootstrap ghép cặp 2.000 mẫu lại theo câu, báo small − base bằng điểm phần trăm. ID, tham chiếu, hash audio, manifest và giao thức phải khớp. Lỗi hoặc lượt chạy thiếu làm kết quả không hợp lệ.
- Chạy tuần tự trong các process mới để tách cache/RSS. Mặc định không warm-up; mẫu đầu là lạnh. `--warmup N` lặp mẫu đầu ngoài phần đo thời gian/chất lượng, nhưng vẫn có thể ảnh hưởng đỉnh bộ nhớ.
- RTF gồm đọc audio, tiền xử lý và giải mã, không gồm tải model hay `sf.info`. RSS là đỉnh tiến trình Linux. CUDA allocated/reserved là số của allocator, không phải tổng VRAM `nvidia-smi`. Dành riêng GPU; ghi nhiệt độ/tải nền và thứ tự chạy.
- Lưu HEAD, hash diff/status và mã runner, comparator, metrics, pipeline, kể cả file chưa theo dõi và thay đổi dependency.

## Chạy lại ở revision cũ

Dùng WAV và trọng số cục bộ đã xác minh; thư mục kết quả phải mới. Chạy dev trước, rồi holdout không chỉnh tham số. Kết quả gốc: `outputs/benchmarks/official-base-small-dev250-20261109` và `outputs/benchmarks/official-base-small-holdout500-20261109`.

```sh
BASE=models/official/acquisition-20261109/vinai/PhoWhisper-base/7ebdb9e88f5cc5271fb88f4d642c82ff9388650e/native.pt
SMALL=models/official/acquisition-20261109/vinai/PhoWhisper-small/a86b604c346caf7148c37512eafe783a16420adb/native.pt
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_model_sizes --base-checkpoint "$BASE" --small-checkpoint "$SMALL" --manifest benchmarks/manifests/viet_bud500_dev_250.csv --disjoint-from benchmarks/manifests/viet_bud500_holdout_500.csv --output-dir outputs/benchmarks/official-base-small-dev250-rerun --warmup 0
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_model_sizes --base-checkpoint "$BASE" --small-checkpoint "$SMALL" --manifest benchmarks/manifests/viet_bud500_holdout_500.csv --disjoint-from benchmarks/manifests/viet_bud500_dev_250.csv --output-dir outputs/benchmarks/official-base-small-holdout500-rerun --warmup 0
```

- Pilot dùng thư mục khác và `--limit 2`; không dùng làm bằng chứng chọn model.
- `comparison.json` / `comparison.md` giữ chênh lệch chất lượng, tỉ lệ tài nguyên và CI. Chỉ số tương đối là `null` nếu base bằng 0. Dự đoán thô nằm trong `base/` và `small/`.

## Tiêu chí đánh giá công bố trước

- Không tự đổi mặc định. Ứng viên cần đủ holdout 500, không lỗi, WER thấp hơn, CER không tăng, cận trên CI WER 95% < 0, RTF < 1 và cả đỉnh CUDA allocated/reserved nằm trong bộ nhớ thực sự khả dụng.
- Công bố trung vị/p95 và các tỉ lệ tài nguyên; số CPU không chứng minh đủ VRAM. Script không tự xác nhận nguồn chính thức, bộ holdout hay toàn bộ tiêu chí.
- Tham khảo [rollback native lịch sử](model-migration-small.vi.md), không áp `PHOWHISPER_MODEL_PATH` cho runtime CT2.
