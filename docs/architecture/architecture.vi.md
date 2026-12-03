# Kiến trúc hiện tại

[English](architecture.md) · **Tiếng Việt**

## Thành phần

| Thành phần | Vai trò |
| --- | --- |
| `src/phowhisper/pipeline.py` | Nạp PhoWhisper-small CT2 cục bộ đã xác minh; mỗi worker dùng chung backend theo đường dẫn, thiết bị và độ chính xác. CPU mặc định INT8, CUDA FP16. |
| `src/phowhisper/longform.py` | Silero VAD, chia đoạn không chồng lấn theo chỉ số mẫu, giải mã văn bản CT2 với dự phòng theo nhiệt độ. JSON giữ vùng VAD, các đoạn và tín hiệu cần kiểm tra. |
| `src/phowhisper/lambda_handler.py` | Kiểm tra JSON, Base64 và PCM WAV trước khi nạp model. Xử lý PCM không cần FFmpeg, dọn thư mục tạm cả khi lỗi và trả thông báo lỗi chung. |
| `app.web` | Gradio cục bộ; tách giao diện, kiểm tra WAV và CLI. Chạy loopback, không chia sẻ public, tối đa một lượt suy luận đồng thời. |
| `frontend/`, `deploy/` | Trang tĩnh gửi yêu cầu Lambda và Docker image CPU tối giản. |
| `evaluation/`, `training/local/` | Chấm WER/CER không nạp model; huấn luyện và xuất model HF ngoại tuyến, sau đó chuyển sang CT2 để suy luận. |

## Giới hạn

- Không suy luận native Whisper, không tự tải trọng số, không quay về native hoặc GPT-2 khi CT2 lỗi.
- `timestamp_source="chunk"` biểu thị khoảng bao của đoạn âm thanh, không phải căn chỉnh theo từ hoặc token thời gian.
- Lambda không cho khách chọn model, thiết bị hay LM theo từng yêu cầu. Danh sách `Origin` không thay thế xác thực.
- Gói runtime không chứa corpus, công cụ phát triển, báo cáo hay ứng dụng cũ. Gradio chỉ có trong extra `web`, không nằm trong image Lambda.
- Ruff `0.14.5` chỉ kiểm tra định dạng (`select = []`). Smoke test tổng hợp không chứng minh chất lượng ASR, tải CPU hay hành vi AWS thực tế.

## Đọc tiếp

- [Cách sử dụng](../guides/usage.vi.md) · [Triển khai Lambda](../deployment/deployment.vi.md)
- [PhoWhisperLive: lớp xử lý luồng đề xuất, chưa triển khai](phowhisper-live.vi.md)
