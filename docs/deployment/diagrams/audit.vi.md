# Rà soát sơ đồ PhoWhisper

[English](audit.md) · **Tiếng Việt**

## Phạm vi và điểm cần xác nhận

- **Đang có:** [`lambda_handler.py`](../../../src/phowhisper/lambda_handler.py) xử lý đồng bộ PCM WAV tối đa 30 giây. [`pipeline.py`](../../../src/phowhisper/pipeline.py) chạy PhoWhisper-small CT2 cục bộ. Đây không phải luồng upload S3/SQS hoặc phiên Live.
- **Đề xuất:** upload batch tối đa 300 giây và PhoWhisperLive là hai thiết kế khác nhau. Không dùng sơ đồ beta để suy ra hạ tầng đã chạy. [Bản triển khai đồng bộ](../deployment.vi.md) là tài liệu hiện trạng.
- **Live chưa chốt:** mã đóng WebSocket và các giá trị timeout; `final` chỉ kết đoạn, `completed` mới kết phiên. Khi socket mất, không bảo đảm gửi được sự kiện lỗi hoặc `final`.
- **Upload chưa triển khai:** các trạng thái lease, xử lý DLQ, giữ phiên bản S3 và hạn lưu là đề xuất từ Mermaid và phần diễn giải. Không suy ra các cấu hình này từ handler đồng bộ.

## Kiểm kê và bàn giao

**Ký hiệu:** **K1** = HTML qua `self_check.py` và `verify_geometry.py`; đã render 1× và xem ảnh ở khổ nhúng 760 px. **T** = giữ bản gốc, đã mở xem; không chấm theo hình học Minimal Light. Hình tham khảo có chữ nhỏ ở khổ nhúng, nên mở bản nguyên kích thước.

| Asset (dưới `docs/assets/`) | Nguồn đối chiếu / trang sử dụng | Quyết định | Kiểm tra |
| --- | --- | --- | --- |
| [activity/upload.svg](../../assets/activity/upload-vi.svg) | [Activity](activity.vi.md) · Mermaid upload | Vẽ lại; lease, ACK và retry ở cột bên cạnh | K1 |
| [activity/live.svg](../../assets/activity/live-vi.svg) | [Activity](activity.vi.md) · Mermaid Live | Vẽ lại; giữ luồng nhận/giải mã trên một trục, tách flush và quá tải sang cột nhánh | K1 |
| [sequence/upload-create.svg](../../assets/sequence/upload-create-vi.svg) | [Sequence](sequence.vi.md) · tạo tác vụ | Vẽ lại; tách hết quota và cấp form | K1 |
| [sequence/upload-worker.svg](../../assets/sequence/upload-worker-vi.svg) | [Sequence](sequence.vi.md) · worker và phần ACK | Vẽ lại; giữ phiên bản S3 và thứ tự lưu trước ACK | K1 |
| [sequence/upload-status.svg](../../assets/sequence/upload-status-vi.svg) | [Sequence](sequence.vi.md) · lấy kết quả | Vẽ lại; thể hiện vòng hỏi định kỳ | K1 |
| [sequence/live.svg](../../assets/sequence/live-vi.svg) | [Sequence](sequence.vi.md) · Mermaid Live | Vẽ lại; bỏ actor người dùng vào nhãn giai đoạn; các frame sau upgrade vẫn đi qua ALB | K1 |
| [job-state/upload.svg](../../assets/job-state/upload-vi.svg) | [Job state](job-state.vi.md) · Mermaid upload | Vẽ lại; gộp bốn cạnh hết hạn thành một điều kiện được liệt kê | K1 |
| [job-state/live.svg](../../assets/job-state/live-vi.svg) | [Job state](job-state.vi.md) · Mermaid Live | Xuất từ chính HTML ở dòng kế tiếp; điều kiện lỗi chuyển thành bảng thay vì chín cạnh | K1 |
| [job-state/websocket-session-vi.html](../../assets/job-state/websocket-session-vi.html) | [Job state](job-state.vi.md) · nguồn của SVG Live | HTML độc lập; giữ ghi chú vận hành ngoài hình, không duy trì một vòng đời khác | K1 |
| [topology/upload.svg](../../assets/topology/upload-vi.svg) | [Topology](topology.vi.md) · luồng chính upload | Vẽ lại; tách trình duyệt, dữ liệu và worker | K1 |
| [topology/upload-operations.svg](../../assets/topology/upload-operations-vi.svg) | [Topology](topology.vi.md) · vận hành | Vẽ lại; tách đóng gói, DLQ và giám sát | K1 |
| [topology/live.svg](../../assets/topology/live-vi.svg) | [Topology](topology.vi.md) · Mermaid Live | Vẽ lại; tuyến WSS riêng, tóm tắt hosting và danh tính dưới tuyến chính | K1 |
| [deployment/aws-deployment-beta.svg](../../assets/deployment/aws-deployment-beta-vi.svg) | [AWS beta](README.vi.md#phowhisperlive) · Topology Live | Vẽ lại; CloudFront ngoài Region, Fargate trong subnet riêng, giữ icon CloudFront/S3/Cognito | K1 |
| [deployment/aws-deployment-upload-beta.svg](../../assets/deployment/aws-deployment-upload-beta-vi.svg) | [AWS beta](README.vi.md) · bản upload theo tác vụ | Giữ nguyên theo ghi chú lịch sử; không phải hạ tầng đã triển khai | T |
| [deployment/deploy_architecture.png](../../assets/deployment/deploy_architecture.png) | Ảnh AWS cũ; trước rà soát không được nhúng trong `docs/` | Giữ làm lưu trữ; PyTorch/GPT-2 trong ảnh không còn là runtime | T |
| [architecture/phowhisper-live-architecture.svg](../../assets/architecture/phowhisper-live-architecture-vi.svg) | [Kiến trúc PhoWhisperLive](../../architecture/phowhisper-live.vi.md) · cấu hình model và pipeline CT2 | Vẽ lại; giữ luồng audio, cross-attention K/V và vòng token trong cùng lượt giải mã | K1 |
| [architecture/phowhisper-live-architecture.png](../../assets/architecture/phowhisper-live-architecture.png) | [Kiến trúc PhoWhisperLive](../../architecture/phowhisper-live.vi.md) · bản slide | Xuất lại từ SVG cùng nội dung, 3200 × 1800 | Mở kiểm tra PNG |
| [architecture/phowhisper-lm-pipeline.png](../../assets/architecture/phowhisper-lm-pipeline.png) | Hình thử nghiệm LM cũ; trước rà soát không được nhúng trong `docs/` | Giữ để đối chiếu lịch sử; native/GPT-2 không thuộc PhoWhisperLive | T |
| [architecture/whisper-architecture.png](../../assets/architecture/whisper-architecture.png) | [Kiến trúc PhoWhisperLive](../../architecture/phowhisper-live.vi.md) · hình Whisper tham khảo | Giữ nguyên ảnh bên ngoài; không Việt hóa hay sửa hình gốc | T |
