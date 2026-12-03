# Sơ đồ triển khai PhoWhisper trên AWS

[English](README.md) · **Tiếng Việt**

Xem [thiết kế PhoWhisperLive](#phowhisperlive) hoặc [bảng rà soát từng asset](audit.vi.md). **Upload batch bên dưới là thiết kế tạm gác, không phải bước triển khai Live.**

**Thiết kế mục tiêu cho beta theo lời mời**, không phải hạ tầng đã triển khai. Người dùng tải audio tối đa 5 phút và nhận transcript tiếng Việt dạng văn bản. Mã hiện tại vẫn dùng Function URL đồng bộ, chỉ nhận WAV tối đa 30 giây; xem [hướng dẫn hiện tại](../deployment.vi.md).

| Sơ đồ | Nội dung |
| --- | --- |
| [Sơ đồ kiến trúc AWS cho upload (SVG)](../../assets/deployment/aws-deployment-upload-beta-vi.svg) | Bản cũ giữ nguyên, dùng [biểu tượng chính thức của AWS](https://aws.amazon.com/architecture/icons/) |
| [Topology](topology.vi.md) | Dịch vụ AWS, đường đi dữ liệu và giám sát |
| [Sequence](sequence.vi.md) | Đăng nhập, tạo job, upload, xử lý và lấy kết quả |
| [Activity](activity.vi.md) | Các quyết định của worker, lỗi và retry |
| [State machine](job-state.vi.md) | Vòng đời job, lease và hết hạn |

## Cấu hình beta cho upload

- CloudFront dùng HTTPS mặc định và OAC để đọc bucket frontend private. Không cần domain riêng, NAT Gateway hay GPU chạy thường trực.
- Upload trực tiếp vào bucket audio private bằng presigned POST ngắn hạn với đúng key của job và trần ví dụ **20 MiB**. Worker kiểm tra định dạng và giới hạn **300 giây audio giải mã** trước khi gọi model. Đây là giới hạn đầu vào, không phải cam kết thời gian trả kết quả.
- Bắt đầu đo CT2 CPU INT8 ở **4 GiB** và tối đa **2 lượt xử lý đồng thời**. Đặt quota theo tài khoản và toàn hệ thống (ví dụ **10 job/ngày**), kiểm tra trước khi cấp POST. SQS batch size 1, retry hữu hạn. Chốt timeout sau khi đo cold/warm latency, peak RAM và chi phí/job.
- DynamoDB lưu chủ job, trạng thái và transcript. Audio hết hạn bằng S3 Lifecycle; nếu bật versioning phải dọn cả phiên bản cũ. DynamoDB TTL dọn job sau hạn giữ kết quả (ví dụ một ngày); API kiểm tra hạn chủ động vì TTL không xóa ngay. Không ghi audio, URL upload hay transcript vào log.
- Đặt cảnh báo AWS Budgets ở **$5 / $15 / $30**. Cảnh báo có độ trễ, không phải trần chi phí. Runbook tối thiểu: ngừng cấp POST mới và tắt event source mapping SQS khi cần dừng inference; các POST đã cấp còn hiệu lực đến lúc hết hạn.

## PhoWhisperLive

![Kiến trúc beta AWS: web tĩnh qua CloudFront/S3, Cognito, WebSocket qua ALB đến ECS Fargate](../../assets/deployment/aws-deployment-beta-vi.svg)

### Danh mục SVG

| Loại | Upload theo tác vụ | PhoWhisperLive |
| --- | --- | --- |
| Thành phần | [Luồng chính](../../assets/topology/upload-vi.svg) · [Vận hành](../../assets/topology/upload-operations-vi.svg) | [Topology Live](../../assets/topology/live-vi.svg) |
| Trình tự | [Gửi tệp](../../assets/sequence/upload-create-vi.svg) · [Xử lý](../../assets/sequence/upload-worker-vi.svg) · [Lấy kết quả](../../assets/sequence/upload-status-vi.svg) | [Sequence Live](../../assets/sequence/live-vi.svg) |
| Hoạt động | [Activity upload](../../assets/activity/upload-vi.svg) | [Activity Live](../../assets/activity/live-vi.svg) |
| Vòng đời | [Tác vụ upload](../../assets/job-state/upload-vi.svg) | [Phiên Live](../../assets/job-state/live-vi.svg) |

Xem diễn giải và mã nguồn tại [Topology](topology.vi.md), [Sequence](sequence.vi.md), [Activity](activity.vi.md) và [Job state](job-state.vi.md).

### Giả định và cấu hình AWS

- **Phạm vi:** beta theo lời mời; chưa cần SSR; không lưu audio/bản chép ở server và không khôi phục phiên mất kết nối.
- **Web:** [Next.js static export](https://nextjs.org/docs/app/guides/static-exports) qua CloudFront/S3 private với OAC. Ánh xạ route tĩnh có thư mục tới `index.html`; đăng ký đúng callback Cognito và giữ query cho client. Nếu cần SSR, thay riêng origin web.
- **Audio:** hostname Live riêng đi từ trình duyệt qua [ALB có WebSocket](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-listeners.html) tới ECS; không qua Next.js, Lambda hoặc SQS.
- **Danh tính:** Cognito public app client, Authorization Code + PKCE, hạn chế tự đăng ký. Kiểm `Origin` trước upgrade; xác thực `start` đầu tiên trong thời gian ngắn. Kiểm chữ ký/JWKS, `iss`, `exp`, `token_use=access` và `client_id` theo [hướng dẫn Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-verifying-a-jwt.html). Không gửi token trong URL hoặc log payload; hạn chế cả socket chưa xác thực, không nhận audio sau khi token hết hạn.
- **Mạng:** ACM cho CloudFront ở `us-east-1`, ACM của ALB cùng Region với ALB. ALB công khai trên hai subnet thuộc hai AZ; ECS Fargate ở subnet riêng, target group `ip`, security group của task chỉ nhận từ ALB. NAT cho JWKS, ECR và CloudWatch; tính chi phí và triển khai theo AZ nếu cần HA.
- **Suy luận:** warm-up trước `/readyz`, bắt đầu CT2 CPU INT8. Nếu p95 không đạt, thử ECS trên EC2 GPU với CT2 CUDA FP16; Fargate trong sơ đồ không dùng GPU.
- **Vận hành:** đặt heartbeat, idle timeout, drain hữu hạn; socket đang mở không di chuyển sang replica khác. Theo dõi số phiên, hàng đợi, p95 qua CloudWatch và cảnh báo qua AWS Budgets. ALB, NAT và task luôn bật vẫn phát sinh phí khi rảnh.

Xem [đặc tả ứng dụng và công nghệ](../../architecture/phowhisper-live.vi.md). Cả hai sơ đồ AWS là thiết kế đề xuất; repo hiện chưa provision hạ tầng Live hoặc upload batch.
