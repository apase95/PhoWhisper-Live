# Tài liệu PhoWhisper

[English](README.md) · **Tiếng Việt**

| Nhóm | Bắt đầu từ đâu? |
| --- | --- |
| **Sử dụng** | [Bắt đầu](guides/usage.vi.md) · [Giao diện Gradio](guides/local-app.vi.md) · [Tệp âm thanh dài](guides/longform.vi.md) |
| **Kiến trúc** | [Hệ thống hiện tại](architecture/architecture.vi.md) · [Thiết kế PhoWhisperLive](architecture/phowhisper-live.vi.md) |
| **Triển khai** | [Lambda hiện tại](deployment/deployment.vi.md) · [Sơ đồ AWS Live](deployment/diagrams/README.vi.md#phowhisperlive) |
| **Huấn luyện** | [Tinh chỉnh ngoại tuyến](training/local-training.vi.md) · [Thử nghiệm LoRA trên Kaggle](training/kaggle-training.vi.md) |
| **Đánh giá** | [Nguồn dữ liệu tiếng Việt cho âm thanh dài](evaluation/longform-datasets.vi.md) |
| **Lưu trữ** | [Mã và tài liệu lịch sử](archive/archive.vi.md) |

## Thư mục ảnh

| Thư mục dưới `assets/` | Nội dung |
| --- | --- |
| `architecture/` | Kiến trúc Whisper, PhoWhisperLive và pipeline lịch sử |
| `deployment/` | Tổng quan hạ tầng AWS |
| `topology/`, `sequence/` | Thành phần hệ thống và trình tự tương tác |
| `activity/`, `job-state/` | Luồng xử lý và vòng đời tác vụ/phiên |

Các trang sơ đồ hiển thị **SVG** trước; mở mục **Mã Mermaid** để xem hoặc chỉnh nguồn. Cả upload batch và PhoWhisperLive là thiết kế đề xuất, không phải hạ tầng đã chạy.
