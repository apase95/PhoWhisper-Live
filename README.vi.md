# PhoWhisper-Live

[English](README.md) · **Tiếng Việt**

[![Tài liệu](https://img.shields.io/badge/docs-Ti%E1%BA%BFng%20Vi%E1%BB%87t-blue?style=for-the-badge)](docs/README.vi.md)
[![Snapshot v0.1](https://img.shields.io/badge/release-v0.1-blue?style=for-the-badge)](https://github.com/apase95/PhoWhisper-Live/releases/tag/v0.1)

**PhoWhisper-Live hướng tới phiên âm tiếng Việt từ micro theo thời gian thực, dùng PhoWhisper-small trên CTranslate2.** Lớp streaming sẽ giải mã lại các cửa sổ âm thanh và gửi chữ tạm (`partial`) rồi chốt từng đoạn (`final`). Trọng số và kiến trúc encoder/decoder không đổi.

> **Trạng thái:** phiên âm ngoại tuyến đã có. Next.js, WebSocket và triển khai AWS Live hiện là thiết kế, chưa có lệnh chạy Live hay số đo độ trễ trực tiếp.

![Thiết kế PhoWhisper-Live: phiên âm thanh, PhoWhisper-small CT2 và cập nhật bản chép](docs/assets/architecture/phowhisper-live-architecture-vi.svg)

## Tính năng

| Bạn muốn làm gì? | Dùng gì? | Trạng thái |
| --- | --- | --- |
| Phiên âm tệp tiếng Việt | `phowhisper --audio` hoặc `phowhisper.pipeline.transcribe` | Có sẵn, chạy ngoại tuyến |
| Phiên âm bản ghi dài | `phowhisper-longform`, Silero VAD, JSON theo đoạn | Có sẵn; mốc thời gian là khoảng đoạn, không căn từng từ |
| Thử với micro trên máy cá nhân | `phowhisper-app` (Gradio) | Có sẵn; ghi xong mới phiên âm, không phải streaming |
| Hiển thị chữ khi đang nói | Next.js + TypeScript + AudioWorklet → WebSocket → FastAPI + CT2 | [Thiết kế Live](docs/architecture/phowhisper-live.vi.md) |
| So sánh chất lượng Live với ngoại tuyến | Replay theo thời gian thực, độ trễ `partial`/`final`, WER/CER giữ dấu | Mốc phát triển tiếp theo |

## Cài đặt

**1. Clone repo và cài runtime Python.** Nên dùng Python 3.12 trong môi trường riêng.

```sh
git clone https://github.com/apase95/PhoWhisper-Live.git
cd PhoWhisper-Live
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

**2. Chuẩn bị artifact PhoWhisper-small CT2.** Runtime chỉ đọc model cục bộ, không tải trọng số khi suy luận. Có thể dùng artifact CT2 đã xác minh, hoặc chuyển snapshot HF cục bộ của `vinai/PhoWhisper-small` tại revision `a86b604c346caf7148c37512eafe783a16420adb`:

<a id="prepare-a-model"></a>

```sh
pip install -e '.[ct2-conversion]'
python -m scripts.convert.convert_ct2 --source /approved/hf-small \
  --output /models/ct2-small --quantization float32
export PHOWHISPER_CT2_MODEL_PATH=/models/ct2-small
```

Giữ `conversion.json` và hash nguồn. CPU mặc định dùng INT8; đặt `PHOWHISPER_DEVICE=cuda` để dùng GPU với CUDA/cuDNN tương thích, mặc định FP16. Đường dẫn phải trỏ tới thư mục CT2, không phải file `.pt`. Khởi động lại tiến trình nếu thay artifact.

## Chạy nhanh

```sh
phowhisper --audio audio.wav
phowhisper-longform --audio recording.wav --output transcript.json
```

Muốn dùng giao diện cục bộ: `pip install -e '.[web]'`, rồi `phowhisper-app`. Muốn chấm bản chép: `phowhisper-evaluate pairs.jsonl`; mỗi dòng có `reference` và `hypothesis`. Xem [hướng dẫn sử dụng](docs/guides/usage.vi.md) và [benchmark](benchmarks/README.md).

## Lộ trình Live

1. **Replay audio:** phát PCM16 mono 16 kHz theo tốc độ thật; đo WER/CER và độ trễ so với CT2 ngoại tuyến.
2. **Phiên WebSocket:** FastAPI quản lý bộ đệm, VAD và lịch giải mã; `final` chốt một đoạn, `completed` chốt cả phiên.
3. **Giao diện Next.js + TypeScript:** thu micro bằng AudioWorklet, kiểm tra thông điệp ở runtime và thay chữ tạm theo `segment_id`/`revision`.
4. **AWS pilot:** thử tải và đo p95 trước khi mở rộng. [Thiết kế AWS Live](docs/deployment/diagrams/README.vi.md#phowhisperlive) tách frontend khỏi luồng WSS.

## Đọc thêm

- [Tài liệu tiếng Việt](docs/README.vi.md) · [Kiến trúc hệ thống](docs/architecture/architecture.vi.md) · [Giao thức Live](docs/architecture/phowhisper-live.vi.md#ui-và-hợp-đồng-websocket-v1).
- [Huấn luyện ngoại tuyến](docs/training/local-training.vi.md) · [LoRA trên Kaggle](docs/training/kaggle-training.vi.md). Không cần PyTorch hay LoRA trong runtime Live.
- [Lambda WAV đồng bộ](docs/deployment/deployment.vi.md) và `frontend/` được giữ để dùng luồng upload hiện có. [Bản v0.1](https://github.com/apase95/PhoWhisper-Live/releases/tag/v0.1) là snapshot trước khi dọn mã: checkout `v0.1` để tái lập công cụ đã ngừng hỗ trợ.

## Kiểm thử

```sh
pip install -e '.[dev,web,training,lora,conversion,ct2-conversion]'
python -m pytest tests -q
```

Kiểm thử tổng hợp không chứng minh chất lượng ASR hoặc SLA. Repo không kèm trọng số, corpus hay audio riêng.

## Giấy phép

Mã nguồn do dự án sở hữu được cấp theo [giấy phép MIT](LICENSE). Giấy phép này không thay đổi điều khoản của mã, thư viện, hình ảnh, biểu tượng hoặc dữ liệu và chú thích benchmark từ bên thứ ba. [PhoWhisper-small của VinAI](https://huggingface.co/vinai/PhoWhisper-small) được công bố theo BSD 3-Clause. Hãy giữ lại các thông báo bắt buộc và kiểm tra điều khoản gốc trước khi phân phối model hoặc tài liệu bên thứ ba.
