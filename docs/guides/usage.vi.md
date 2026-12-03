# Bắt đầu sử dụng

[English](usage.md) · **Tiếng Việt**

## Cài đặt và chọn model

```sh
pip install -e .
export PHOWHISPER_CT2_MODEL_PATH=/duong-dan/ct2-small
```

- Chỉ dùng thư mục PhoWhisper-small CT2 cục bộ đã xác minh. Xem [cách chuẩn bị model](../../README.vi.md#prepare-a-model).
- Mặc định CPU INT8. Đặt `PHOWHISPER_DEVICE=cuda` để dùng CUDA FP16 với thư viện CT2 tương thích.
- Khởi động lại sau khi thay artifact. Không tự tải model, không chạy native `.pt`, GPT-2 hay kéo giãn âm thanh.

## Chọn cách chạy

| Nhu cầu | Lệnh hoặc API |
| --- | --- |
| Phiên âm tệp | `phowhisper --audio audio.wav` hoặc `phowhisper.pipeline.transcribe("audio.wav")` |
| Âm thanh dài | `phowhisper-longform --audio recording.wav --output private.json` hoặc `phowhisper.longform.transcribe_longform` |
| Đo WER/CER | `phowhisper-evaluate pairs.jsonl` |
| Giao diện cục bộ | `pip install -e '.[web]'`, rồi `phowhisper-app --port 7860` hoặc `python -m app` |
| Trang upload Lambda | Phục vụ `frontend/` qua HTTPS, cấu hình Function URL theo [hướng dẫn triển khai](../deployment/deployment.vi.md). |

- PyAV giải mã tệp. [Chế độ tệp dài](longform.vi.md) thêm Silero VAD và chia đoạn; mốc thời gian là khoảng bao của đoạn, không phải phụ đề theo từ.
- Xem [hướng dẫn Gradio](local-app.vi.md). `phowhisper` là đường dẫn import được hỗ trợ; bí danh lịch sử đã ngừng dùng.

## Định dạng chấm điểm

- Mỗi dòng JSONL là một cặp, ví dụ `{"reference":"xin chào","hypothesis":"xin chào"}`.
- Chuẩn hóa NFC và gộp khoảng trắng; giữ hoa/thường, dấu câu và dấu tiếng Việt. CER không tính khoảng trắng.
- Báo WER/CER trên toàn bộ dữ liệu, không đo hiệu năng. Không chấp nhận tập rỗng hoặc tham chiếu rỗng. Giữ test tách khỏi dữ liệu tinh chỉnh; điểm số không chứng minh không trùng dữ liệu tiền huấn luyện.
