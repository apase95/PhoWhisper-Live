# Thành phần hệ thống (Topology)

[English](topology.md) · **Tiếng Việt**

## Upload: Luồng chính

![Thành phần hệ thống upload](../../assets/topology/upload-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
flowchart TD
    User[Trình duyệt]
    User --> CF[CloudFront]
    User --> Auth[Cognito]
    User --> HTTP[HTTP API]
    User -->|POST đã ký| Audio[S3 audio]
    CF -->|OAC| Web[S3 frontend]
    HTTP --> API[Lambda API]
    API --> DB[(DynamoDB)]
    Audio -->|ObjectCreated| Q[SQS]
    Q --> Worker[Lambda CT2]
    Worker --> DB
```

</details>

- **Frontend:** CloudFront HTTPS + S3 private. Cognito chỉ cấp tài khoản theo lời mời; HTTP API kiểm tra JWT.
- **Backend:** S3 audio private, bật versioning và lifecycle. Worker đọc đúng phiên bản audio đã gắn với job. DynamoDB giữ quota, trạng thái và transcript.

## Upload: Vận hành và giám sát

![Vận hành hệ thống upload](../../assets/topology/upload-operations-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
flowchart TD
    ECR[ECR private] -->|Image theo digest| Worker[Lambda CT2]
    Q[SQS] -->|Hết retry| DLQ[DLQ]
    DLQ --> F[Lambda chốt lỗi]
    F --> DB[(DynamoDB)]
    Worker -.-> CW[CloudWatch]
    DLQ -.-> CW
    CW --> Ops[Người vận hành]
    Budget[AWS Budgets] --> Ops
```

</details>

S3 chỉ phát sự kiện từ prefix upload sang queue cùng Region; queue policy chỉ cho phép bucket nguồn. Mỗi Lambda dùng IAM tối thiểu. CloudWatch theo dõi log API/worker, lỗi, độ trễ, tuổi message và DLQ; AWS Budgets cảnh báo chi phí độc lập.

## Live: Next.js và TypeScript

![Thành phần PhoWhisperLive](../../assets/topology/live-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
flowchart TD
    subgraph Browser[Trình duyệt]
        UI[Next.js App Router + TypeScript]
        Worklet[AudioWorklet và resampler]
        Client[WebSocket và trạng thái bản chép]
        UI --> Worklet --> Client
        Client --> UI
    end
    CF[CloudFront] -->|OAC| S3[S3 private - bản dựng tĩnh Next.js]
    CF -->|HTTPS| UI
    UI <-->|OIDC Code + PKCE| Auth[Cognito User Pool]
    Client <-->|WSS trực tiếp| ALB[Application Load Balancer]
    subgraph VPC[Mạng con riêng]
        ASGI[FastAPI - phiên audio]
        Core[Ring buffer + Silero VAD + scheduler]
        CT2[PhoWhisper-small CT2]
        ASGI --> Core --> CT2
        CT2 -->|text| ASGI
    end
    ALB <--> ASGI
    ASGI -.->|JWKS qua NAT| Auth
    ECR[ECR private] -.->|Image và model theo digest| ASGI
    ASGI -.->|Metrics và log cấu trúc| CW[CloudWatch]
```

</details>

### Phân vai và ranh giới

- **Web:** Next.js phục vụ giao diện và build `AudioWorklet` thành JavaScript riêng. `app.example.com` phục vụ bản dựng tĩnh; Next.js không proxy WebSocket hoặc chạy suy luận.
- **Live:** `live.example.com/ws/live` đi trực tiếp tới ALB. FastAPI kiểm tra `Origin` trước khi nâng cấp kết nối và xác thực phiên bằng access token Cognito trong `start`, không đưa token vào URL.
- **Giao thức:** TypeScript và Python dùng chung JSON Schema có phiên bản, kiểm tra tại biên khi chạy. Audio là PCM16 LE mono 16 kHz, không bọc Base64.
- Xem [sơ đồ AWS Live](../../assets/deployment/aws-deployment-beta-vi.svg).
