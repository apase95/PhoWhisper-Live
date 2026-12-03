# Luồng xử lý (Activity)

[English](activity.md) · **Tiếng Việt**

## Upload: Xử lý tác vụ

![Xử lý tác vụ upload](../../assets/activity/upload-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
flowchart TD
    Start([Nhận thông điệp]) --> Claim{Nhận lease?}
    Claim -->|Có| Decode[Đọc S3 và decode]
    Claim -->|Job không còn chạy| Ack([ACK])
    Claim -->|Lease bận| Retry[Thử lại qua SQS]
    Decode --> Valid{Hợp lệ và ≤ 300 giây?}
    Valid -->|Có| Infer[VAD và CT2]
    Infer --> Done([Lưu transcript và ACK])
    Valid -->|Không| Failed([Ghi lỗi và ACK])
    Infer -.->|Lỗi tạm thời| Retry
    Retry -->|Hết lượt| DLQ[DLQ chốt lỗi]
```

</details>

- Worker đọc đúng phiên bản S3 đã gắn, kiểm tra dung lượng và định dạng thực, rồi giải mã sang mono 16 kHz với trần 300 giây trước khi chạy model.
- Worker ACK khi đã ghi trạng thái cuối hoặc khi job không còn cần xử lý (đã kết thúc, hết hạn, không tồn tại hoặc sai phiên bản). Chỉ lượt còn sở hữu lease được ghi kết quả.
- Lỗi tạm thời ở bất kỳ bước nào hoặc timeout đều giữ message để SQS giao lại sau visibility timeout. Lượt mới chỉ tiếp quản khi lease cũ hết hạn; cấu hình visibility timeout theo [khuyến nghị Lambda–SQS](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html).
- Sau khi hết retry, Lambda chốt lỗi chỉ ghi `failed` nếu job chưa kết thúc, đúng key và phiên bản (nếu đã gắn), không còn lease hợp lệ. Nếu lease còn hiệu lực, hoãn chốt và thử lại.

## Live: Xử lý phiên

![Xử lý phiên Live](../../assets/activity/live-vi.svg)

<details>
<summary>Mã Mermaid</summary>

```mermaid
flowchart TD
    Open([WSS đã upgrade]) --> Auth{start hợp lệ và còn sức chứa?}
    Auth -->|Không| Fail([error, đóng và giải phóng])
    Auth -->|Có| Ready[ready]
    Ready --> Read[Nhận frame hoặc sự kiện]
    Read -->|PCM hợp lệ| Buffer[Ring buffer và Silero VAD]
    Read -->|stop hoặc tới hạn phiên| Drain[Ngừng nhận audio mới và drain]
    Read -->|Frame sai, socket mất hoặc lỗi| Fail
    Buffer --> Gate{Lịch decode hoặc kết đoạn?}
    Gate -->|Chưa tới| Read
    Gate -->|Nhịp update| Partial[Giữ yêu cầu partial mới nhất]
    Partial -.->|Worker trả kết quả còn hiệu lực| EmitP[Phát partial]
    Partial --> Read
    Gate -->|VAD hoặc hết cửa sổ| Flush[Đóng cửa sổ và ưu tiên flush đoạn]
    Drain --> Flush
    Flush --> Work[Decode cuối nếu có đoạn chưa chốt]
    Work --> EmitF[Phát final nếu có đoạn]
    Work -.->|Lỗi hoặc quá hạn| Fail
    EmitF --> Closing{Đang drain cả phiên?}
    Closing -->|Không| Read
    Closing -->|Có| Done([completed, đóng sạch])
```

</details>

### Quy tắc khi chốt hoặc quá tải

- Lập lịch bên ngoài luồng nhận audio. Khi chờ chốt một đoạn, vẫn giữ âm đầu của câu tiếp theo trong bộ đệm hữu hạn.
- Nếu hàng đợi hoặc bộ đệm đầy, báo quá tải và đóng phiên thay vì âm thầm bỏ audio.
- Chỉ dừng cả phiên khi `stop` hoặc hết hạn; kết đoạn vì im lặng không đóng socket.
- Giới hạn thời gian chờ chốt và giải phóng tài nguyên kể cả khi mất mạng.
