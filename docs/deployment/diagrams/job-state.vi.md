# Vòng đời tác vụ và phiên (Job state)

[English](job-state.md) · **Tiếng Việt**

## Upload: Trạng thái tác vụ

![Trạng thái tác vụ upload](../../assets/job-state/upload-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
stateDiagram-v2
    [*] --> pending: Tạo job
    pending --> processing: Nhận lease
    pending --> failed: DLQ
    processing --> processing: Thử lại
    processing --> done: Lưu kết quả
    processing --> failed: Lỗi đầu vào / DLQ
    pending --> expired: Hết hạn
    processing --> expired: Hết hạn
    done --> expired: Hết hạn
    failed --> expired: Hết hạn
    expired --> [*]: TTL
```

</details>

- `pending`: đã giữ quota, chờ upload hoặc chờ SQS. UI có thể báo **Đang xếp hàng** sau khi S3 xác nhận upload mà không cần ghi thêm trạng thái `queued`.
- `processing`: đã nhận lease và gắn phiên bản audio. Mỗi lần retry có lease riêng; lượt cũ không thể ghi đè kết quả của lượt mới.
- `done` lưu transcript; `failed` lưu mã lỗi. Lambda chốt lỗi từ DLQ có thể chuyển cả `pending` sang `failed` nếu worker chưa từng nhận được lease.
- `expired` được tính theo deadline, không cần Lambda định kỳ. API ngừng trả dữ liệu ngay khi hết hạn, dù DynamoDB TTL chưa dọn bản ghi. Hạn upload, hạn xử lý và hạn giữ kết quả là các mốc riêng.

## Live: Trạng thái phiên

![Vòng đời WebSocket: mở phiên, truyền audio, đóng sạch hoặc kết thúc bất thường](../../assets/job-state/live-vi.svg)

[Mở HTML độc lập](../../assets/job-state/websocket-session-vi.html) — đây là nguồn của SVG phía trên.

<details>
<summary>Mã Mermaid</summary>

```mermaid
stateDiagram-v2
    [*] --> connecting: Mở WSS
    connecting --> authenticating: Upgrade thành công
    connecting --> failed: Lỗi handshake
    authenticating --> ready: start hợp lệ và giữ slot
    authenticating --> failed: Sai token, quá hạn hoặc hết slot
    ready --> streaming: PCM đầu tiên
    ready --> draining: stop hoặc hết hạn phiên
    streaming --> streaming: partial hoặc final của một đoạn
    streaming --> draining: stop hoặc hết hạn phiên
    draining --> completed: Flush xong và đã gửi completed
    ready --> failed: Lỗi giao thức hoặc server
    streaming --> failed: Quá tải hoặc lỗi model
    draining --> failed: Flush lỗi hoặc quá hạn
    authenticating --> disconnected: Socket mất
    ready --> disconnected: Socket mất
    streaming --> disconnected: Socket mất
    draining --> disconnected: Socket mất
    completed --> [*]
    failed --> [*]
    disconnected --> [*]
```

</details>

- `completed` nghĩa là server đã gửi thông điệp kết thúc, không phải đã lưu transcript. State và audio sống trong RAM của task giữ socket; không có DynamoDB, retry SQS hay resume phiên cũ. Khi task mất, client mở phiên mới và có thể giữ phần `final` đã nhận trên giao diện.
- Vòng đời **đoạn** bên trong `streaming` là: `open → flushing → finalized`. `partial` chỉ cập nhật đoạn `open`; `final` khóa ID đoạn. VAD mở đoạn mới khi lại có lời nói. Đóng phiên phải giải phóng slot và bỏ kết quả đến muộn.
