# So sánh chế độ phiên âm small trước CT2

[English](comparison.md) · **Tiếng Việt**

> Phép đo lịch sử ở `a04fc72`. Xem [cách dùng hiện tại](../guides/usage.vi.md) và [lưu trữ](archive.vi.md).

## Viet-BUD500

Ngày 2026-11-10, mặc định lịch sử là small chính thức, không tự tinh chỉnh, chạy OpenAI Whisper/PyTorch. Chưa có đối chứng HF small cùng giao thức để kết luận mức giảm VRAM hay tăng tốc.

| Viet-BUD500 holdout 500 | Public fast | Public rescore |
|---|---:|---:|
| WER / CER | 9,4854% / 6,4873% | 7,8500% / 5,8158% |
| Exact match | 47,8% | 52,0% |
| RTF | 0,18649 | 0,44159 |
| S / D / I | 271 / 60 / 104 | 195 / 80 / 85 |

- Fast giữ dự phòng theo nhiệt độ. Rescore dùng beam 5 + GPT-2; so cả luồng, không cô lập tác dụng LM. Tổng WER giảm nhưng số từ mất tăng. Không bảo đảm giữ mọi từ phủ định hoặc chứng minh dữ liệu mới hoàn toàn.
- Xem [báo cáo đầy đủ](../../reports/phowhisper-small-public-modes-vietbud500-20261110.md).

## VietMed100 và đối chứng base/small

- VietMed all100: WER fast/rescore 15,8623%/15,0712%; test15: 17,4479%/18,4896%. 100 clip khoảng 625 giây, không phải 100 giờ. Xem [báo cáo bốn cấu hình](../../reports/vietmed100-base-small-fast-rescoring-20261109.md).
- Audio cá nhân chỉ có thời gian, không có bản tham chiếu.
- [Đối chứng base/small 2026-11-09](phowhisper-small-evaluation.vi.md) dùng nhiệt độ 0, không phải public fast fallback. Small giảm WER nhưng tăng CER và CI hai phía chứa 0. Quyết định chọn small sau đó không đảo kết luận cũ; không đổi nhãn báo cáo base.
