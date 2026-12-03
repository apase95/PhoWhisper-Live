# Trình tự tương tác (Sequence)

[English](sequence.md) · **Tiếng Việt**

## Upload: Tạo tác vụ và gửi tệp

![Tạo tác vụ và gửi tệp](../../assets/sequence/upload-create-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
sequenceDiagram
    participant B as Trình duyệt
    participant G as API
    participant S as S3 audio
    B->>G: POST /jobs + token
    G->>G: Xác thực và giữ quota
    alt Hết quota
        G-->>B: 429
    else Còn quota
        G-->>B: jobId + form POST
        B->>S: Upload trực tiếp
        S-->>B: Kết quả upload
    end
```

</details>

Browser tải trang qua CloudFront và đăng nhập Cognito để lấy access token. API kiểm tra quota và tạo job `pending` trong cùng giao dịch DynamoDB. Form presigned POST có hạn ngắn. Chỉ upload thành công mới phát sự kiện xử lý.

## Upload: Xử lý âm thanh

![Lambda xử lý tác vụ](../../assets/sequence/upload-worker-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
sequenceDiagram
    participant S as S3 và SQS
    participant W as Lambda xử lý
    participant D as DynamoDB

    S->>W: Giao sự kiện
    W->>D: Nhận lease
    W->>S: Đọc audio từ S3
    W->>W: Decode, VAD, CT2
    W->>D: Ghi transcript
```

</details>

S3 phát `ObjectCreated`, SQS giao message cho Lambda. Worker đọc file theo **phiên bản đầu tiên được chấp nhận**, không đọc object mới nhất theo key. Worker chỉ báo thành công cho SQS sau khi lưu kết quả. Xem [activity](activity.vi.md) cho nhánh lỗi và retry.

## Upload: Lấy kết quả

![Trình duyệt lấy kết quả](../../assets/sequence/upload-status-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
sequenceDiagram
    participant B as Trình duyệt
    participant A as API
    participant D as DynamoDB

    loop Đến khi xong hoặc hết hạn
        B->>A: GET /jobs/{id}
        A->>D: Đọc job
        D-->>A: Trạng thái và dữ liệu
        A-->>B: Trạng thái hoặc kết quả
    end
```

</details>

API xác thực token và kiểm tra chủ sở hữu trước khi trả kết quả.

## Live: Mở phiên và kết đoạn

![Trình tự của một phiên Live](../../assets/sequence/live-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant N as Next.js client
    participant C as Cognito
    participant A as ALB
    participant S as FastAPI Live
    participant M as Worker CT2

    U->>N: Đăng nhập
    N->>C: Authorization Code + PKCE
    C-->>N: Access token
    U->>N: Bật micro
    N->>A: WSS /ws/live + Origin
    A->>S: Chuyển tiếp upgrade
    Note over N,S: Sau upgrade, mọi frame đi qua cùng ALB và WebSocket
    N->>S: start JSON (v, access_token, audio_format)
    S->>S: Kiểm JWT, phiên bản và quota
    alt Không hợp lệ hoặc hết sức chứa
        S-->>N: error rồi đóng (nếu đã upgrade)
    else Chấp nhận
        S-->>N: ready (session_id, limits)
        loop Khi còn thu âm
            N->>S: Khung PCM16 nhị phân
            S->>S: Ring buffer và VAD
            opt Đến nhịp decode
                S->>M: update (snapshot của cửa sổ)
                M-->>S: Text của cửa sổ
                S-->>N: partial (segment_id, revision, text)
            end
            opt VAD kết đoạn
                S->>M: flush đoạn hiện tại
                M-->>S: Text cuối của đoạn
                S-->>N: final (segment_id, revision, text)
            end
        end
        U->>N: Dừng ghi âm
        N->>S: Gửi hết PCM còn đệm, sau đó gửi stop
        opt Còn đoạn chưa chốt
            S->>M: flush cuối
            M-->>S: Text cuối
            S-->>N: final
        end
        S-->>N: completed rồi đóng sạch
    end
```

</details>

### Quy tắc gửi và nhận

- FastAPI từ chối `Origin` không hợp lệ trước khi nâng cấp. Client chỉ gửi `start` một lần và không gửi audio trước `ready`.
- Server ưu tiên `flush` trước `update` đang chờ; không giả định có thể ngắt một lượt CT2 đang chạy. Bỏ kết quả cũ khi trả về nếu đoạn đã chốt.
- `final` chốt một đoạn; `completed` chốt cả phiên. Mất kết nối đột ngột không bảo đảm nhận `final` và không khôi phục phiên.
