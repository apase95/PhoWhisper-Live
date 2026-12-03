# Giao diện Gradio cục bộ

[English](local-app.md) · **Tiếng Việt**

- Dành cho máy cá nhân đáng tin cậy, không phải máy chủ công khai.
- Độc lập với `frontend/` của Lambda; Gradio không nằm trong gói lõi hay image Lambda.

## Cài đặt và khởi động

Chạy từ thư mục gốc, với Python 3.12 và [artifact CT2 đã xác minh](../../README.vi.md#prepare-a-model):

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e '.[web]'
export PHOWHISPER_CT2_MODEL_PATH=/absolute/path/ct2-small
export PHOWHISPER_DEVICE=cpu
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
phowhisper-app --port 7860
```

- Mở `http://127.0.0.1:7860`. Lệnh tương đương: `python -m app` hoặc `python -m app.web.app`. Dùng `phowhisper-app --help` để xem tùy chọn.
- CPU mặc định INT8. CUDA FP16 cần thư viện CT2/CUDA/cuDNN tương thích. PyAV giải mã tệp; không cần PyTorch để suy luận.
- Gradio khóa ở `5.49.1`; extra `web` gồm SoundFile, Librosa và Matplotlib. Khởi động lại sau khi đổi trọng số hoặc đường dẫn vì mỗi tiến trình có bộ nhớ đệm model.
- Chỉ bind loopback, `share=False`, suy luận tuần tự. Không mở qua proxy hoặc tunnel.

## Phiên âm và giới hạn

1. Tải lên hoặc thu âm bằng micro. Micro cần quyền trình duyệt trong ngữ cảnh an toàn, thường là localhost hoặc HTTPS.
2. Xem phổ Log-Mel và bấm **Transcribe**. Gradio lưu bản thu dạng WAV; callback yêu cầu tệp WAV có thật, đọc được và không rỗng.
3. Đổi hoặc xóa âm thanh sẽ xóa kết quả cũ. **Clear** đặt lại đầu vào và kết quả. Giao diện không hiện lỗi nội bộ; nếu lỗi chung, kiểm tra artifact CT2 và cấu hình audio.

- UI không áp các giới hạn PCM/dung lượng của Lambda; tệp dài vẫn tốn bộ nhớ. Dùng [chế độ tệp dài](longform.vi.md) nếu cần VAD và thông tin từng đoạn.
- Analytics tắt; callback không ghi log đường dẫn, audio hay bản chép. Bộ nhớ đệm trình duyệt/Gradio và tệp tạm vẫn có thể tồn tại. Không dùng dữ liệu nhạy cảm trên máy dùng chung.

## Kiểm thử

Smoke test dùng WAV tổng hợp và model giả, kiểm tra các khối Gradio, sự kiện và tuần tự hóa biểu đồ. Vẫn cần thử micro, trình duyệt và suy luận thật trên máy đích để đánh giá chất lượng.
