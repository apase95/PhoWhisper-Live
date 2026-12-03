# So sánh chế độ phiên âm trên VietMed100

[English](vietmed-mode-comparison.md) · **Tiếng Việt**

> Giao thức lịch sử ở `a04fc72`; runner đã ngừng hỗ trợ. Xem [lưu trữ mã](archive.vi.md) và [luồng huấn luyện hiện tại](../training/local-training.vi.md).

## Chạy lại ở môi trường lịch sử

Chạy từ thư mục gốc với Python benchmark. Lệnh đầy đủ:

```
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_vietmed_modes --output-dir outputs/benchmarks/vietmed-base-small-modes-20261109-full
```
Chạy thử hai mẫu (dùng thư mục mới; không đại diện toàn tập):
```
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_vietmed_modes --output-dir outputs/benchmarks/vietmed-base-small-modes-20261109-pilot --limit 2
```

## Giao thức

- Bốn tiến trình mới chạy tuần tự, so checkpoint base/small chính thức nguyên bản, không dùng model tự tinh chỉnh. Public fast giữ temperature fallback; chế độ rescoring beam 5, alpha `0.2`, beta `-0.02`, gamma `-0.2`, ngưỡng âm học `-0.020`. So sánh luồng hoàn chỉnh, không cô lập LM; không train, tinh chỉnh hoặc kéo giãn audio.
- LM ngoại tuyến ở revision `65818d14816b42be09e2201933bf07106d9a2647`, FP32 CUDA. Fast không nạp LM. ASR dùng FP16 CUDA; lỗi/OOM hoặc cảnh báo rescoring làm lượt chạy không hợp lệ, không fallback CPU.
- Batch 1, seed 42, 4 luồng; warm-up `dev[0]` không tính độ trễ. Đo toàn bộ API đồng bộ gồm I/O audio. Đỉnh CUDA đo lại sau warm-up nhưng gồm phân bổ đang tồn tại; RSS là đỉnh tiến trình, không phải phần tăng riêng của model. Một lần chạy thứ tự cố định không đủ kết luận hiệu năng.
- Kiểm hash manifest, audio, checkpoint, sidecar, LM và mã thực thi trước/sau. Ghi JSONL từng mẫu, loại so sánh nếu thiếu lượt; ghép theo thứ tự ID, tham chiếu và hash.
- Tính `all100` và train70/dev15/test15 từ cùng dự đoán. Không khẳng định không trùng dữ liệu tiền huấn luyện hoặc dùng test15 để suy rộng chất lượng. Lĩnh vực y tế và mẫu gần trùng có thể làm lệch kết luận.
- Báo WER/CER giữ dấu, S/D/I/hits, tỷ lệ đúng toàn câu, mean/median/p95 nearest-rank và RTF gộp. Bốn phép ghép cặp dùng bootstrap WER B − A, 2.000 lượt, seed 42; số âm ưu tiên B. Giá trị p một phía và CI 95% hai phía không cùng tiêu chí.

## Kết quả đã lưu (2026-11-09)

Đã kiểm tra từ dự đoán đã lưu: 4 cấu hình × 100 mẫu, không lỗi, không chạy lại khi sửa tài liệu. 100 clip chỉ khoảng 625 giây, tối đa 8 giây/clip.

| Small | Fast WER / CER | Rescore WER / CER |
| --- | --- | --- |
| All100 | 15,8623% / 11,6275% | 15,0712% / 11,1571% |
| Test15 | 17,4479% / 12,4456% | 18,4896% / 13,2545% |

- Rescoring tốt hơn trên all100 nhưng xấu hơn trên test15 nhỏ. Lượt chạy không đổi mặc định; xem [quyết định chọn small](model-migration-small.vi.md).
- [Báo cáo](../../reports/vietmed100-base-small-fast-rescoring-20261109.md) · Cấu hình: `git show a04fc72:configs/evaluations/vietmed100-base-small-modes.json`.
