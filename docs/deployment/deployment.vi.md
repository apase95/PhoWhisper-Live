# Triển khai Lambda CPU qua Function URL

[English](deployment.md) · **Tiếng Việt**

## Phạm vi

- Trang này mô tả nguyên mẫu **đồng bộ** đang có trong repo. Repo không tự tạo tài nguyên AWS; chưa đo tải CPU và độ trễ khởi động lạnh.
- Upload bất đồng bộ tối đa 5 phút và PhoWhisperLive là hai [thiết kế AWS riêng](diagrams/README.vi.md), chưa được triển khai.
- Đích đóng gói: Linux `amd64`, Python 3.12, Amazon Linux 2023. Image dùng dependency trực tiếp đã khóa phiên bản, chưa khóa toàn bộ dependency bắc cầu theo hash. Khi phát hành, khóa cả base-image digest và lưu lock/SBOM theo nền tảng.

## Chuẩn bị artifact và image

1. Chỉ chuyển snapshot HF cục bộ đã được duyệt sang CT2. Nguồn chính thức: `vinai/PhoWhisper-small@a86b604c346caf7148c37512eafe783a16420adb`.
2. Giữ provenance, kiểm tra giấy phép, đối chiếu checksum với nguồn đã xác minh độc lập. Không tải trọng số lúc nhận yêu cầu.
3. Dùng `python -m scripts.convert.convert_ct2 --help` để xem cách chuyển đổi. Chạy từ thư mục gốc:

```sh
mkdir -p deploy/artifacts
cp -r /trusted/ct2-small deploy/artifacts/ct2-small
(cd deploy/artifacts/ct2-small && sha256sum model.bin config.json tokenizer.json \
  preprocessor_config.json vocabulary.json conversion.json > ../ct2-small.sha256)
docker build --platform linux/amd64 -f deploy/Dockerfile -t phowhisper:release .
```

- Build lỗi nếu artifact thiếu hoặc checksum không khớp. `.dockerignore` chỉ đưa mã và artifact cần thiết vào image, không đưa corpus.
- Runtime là CT2 CPU INT8; không có native Whisper/GPT-2. Đường dẫn model: `PHOWHISPER_CT2_MODEL_PATH`. Tên thư mục không chứng minh kiến trúc model.
- Trước khi triển khai, kiểm tra wheel CPU, RAM, chất lượng và khởi động lạnh. Đẩy lên ECR private, chọn image theo digest và Lambda `x86_64`. Role chỉ cần quyền ghi log phù hợp, không cần S3.

## API và giới hạn

| Hạng mục | Giá trị |
| --- | --- |
| Dữ liệu | `{"audio":"BASE64_PCM_WAV"}`; WAV PCM16 mono 16 kHz, không rỗng |
| Giới hạn handler | JSON 5.000.000 byte UTF-8, audio 3.500.000 byte, tối đa 30 giây |
| Giới hạn Lambda | Image 10 GB chưa nén; yêu cầu/phản hồi đồng bộ 6 MB. Base64 làm tăng kích thước. |
| Lỗi | `400` đầu vào sai, `403` origin, `405` phương thức, `413` quá lớn, `503` thiếu model, `500` suy luận lỗi |
| Lưu trữ | Không lưu bản chép; dọn tệp tạm kể cả khi lỗi. |

## Bảo vệ truy cập

- Ưu tiên Function URL `AWS_IAM` và client ký SigV4. Trang tĩnh không ký AWS request; nếu cần truy cập riêng qua trình duyệt, đặt gateway/backend xác thực phía trước. `NONE` là công khai và yêu cầu resource policy rõ ràng.
- Đặt `PHOWHISPER_CORS_ORIGINS=https://your-static-host.example` hoặc danh sách origin chính xác phân cách bằng dấu phẩy; không dùng wildcard. Để handler xử lý `OPTIONS` và CORS, tránh cấu hình trùng ở Function URL. **CORS không phải xác thực.**
- Đặt timeout, memory, reserved concurrency, TLS, hạn lưu log và quota sau khi thử tải. Không ghi audio, transcript, request body hoặc nhúng credential vào frontend. Hạn chế quyền và lưu lượng đi ra khi phù hợp.
- Không tăng giới hạn đồng bộ để giả lập upload dài. Luồng đó cần S3 private, chữ ký ngắn hạn, kiểm tra dung lượng/định dạng, xác thực chủ tác vụ và xử lý bất đồng bộ.
