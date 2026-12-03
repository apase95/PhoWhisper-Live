# Kiến trúc đề xuất: PhoWhisperLive

[English](phowhisper-live.md) · **Tiếng Việt**

![Lớp streaming bao quanh PhoWhisper-small, từ micro qua WebSocket, bộ đệm và VAD đến partial và final](../assets/architecture/phowhisper-live-architecture-vi.svg)

[Bản SVG để chỉnh sửa](../assets/architecture/phowhisper-live-architecture-vi.svg) · [Bản PNG 3200 × 1800 cho slide](../assets/architecture/phowhisper-live-architecture.png)

## Cách đọc sơ đồ

- **Trái:** phiên âm thanh tạo cửa sổ PCM. **Phải:** phiên bản chép xuất `partial` và `final`.
- **Giữa:** đọc từ dưới lên như [kiến trúc Whisper gốc](../assets/architecture/whisper-architecture.png). Log-Mel 80 dải đi qua hai lớp Conv1D và 12 khối encoder. Tại cross-attention, 12 khối decoder chiếu trạng thái encoder thành K và V.
- Decoder dùng `SOT / VI / Transcribe / No TS` (bắt đầu, tiếng Việt, phiên âm, không sinh mốc thời gian). Vòng tự hồi quy dự đoán từng token **trong một lượt giải mã**. Lớp streaming gọi **nhiều lượt** trên các cửa sổ PCM mà không đổi trọng số.

## Luồng xử lý

1. Trình duyệt thu micro bằng `AudioWorklet`, chuyển thành PCM16 mono 16 kHz và gửi các khung nhị phân qua WebSocket. Cùng kết nối trả cập nhật JSON cho giao diện.
2. Service giữ bộ đệm riêng cho mỗi phiên, gồm một ít audio ngay trước lúc phát hiện lời nói để tránh mất âm đầu. VAD (Silero) phát hiện lời nói và khoảng ngừng. Lịch decode định kỳ lấy ảnh chụp cửa sổ audio hiện tại; nếu đang bận, gộp các cập nhật đang chờ thay vì xếp hàng từng khung.
3. Dùng chung PhoWhisper-small CT2 đã nạp sẵn; có thể tái sử dụng loader trong [`pipeline.py`](../../src/phowhisper/pipeline.py). Khóa `language="vi"`, `task="transcribe"`; lần đầu ưu tiên text-only như pipeline hiện tại, không hứa timestamp từng từ.
4. `partial` thay toàn bộ chữ tạm của đoạn hiện tại. Khi VAD báo hết lời hoặc người dùng bấm dừng, decode nốt audio của đoạn rồi phát `final` một lần và chuyển sang đoạn mới. Có thể dùng ID đoạn để giao diện phân biệt hai loại cập nhật. Với lời nói liên tục, cần giới hạn cửa sổ và kiểm tra lỗi lặp/mất chữ ở biên trước khi triển khai rộng.

Đây là **thiết kế**, chưa phải runtime đã triển khai. Luồng upload WAV hiện tại vẫn có thể chạy qua Lambda riêng; phần Live cần một service giữ kết nối và trạng thái phiên.

## Công nghệ và trách nhiệm từng khối

- **Trình duyệt:** Next.js App Router, TypeScript và Web Audio API.
- **Dịch vụ:** Python 3.12, FastAPI/Uvicorn, NumPy, Silero VAD và ONNX Runtime; giữ faster-whisper/CT2 theo [`pyproject.toml`](../../pyproject.toml).
- Đóng gói server bằng extra riêng như `[streaming]`, không đổi Lambda. MVP một tiến trình không cần PyTorch, Redis, Kafka hay cơ sở dữ liệu. Xem [thư viện sơ đồ AWS](../deployment/diagrams/README.vi.md#phowhisperlive).

| Khối trong sơ đồ | Công nghệ | Trách nhiệm và điểm tích hợp |
| --- | --- | --- |
| Micro / AudioWorklet | Next.js Client Components, TypeScript, `getUserMedia`, Web Audio API và resampler có trạng thái | Thu micro, downmix mono, resample xuống 16 kHz và đóng gói signed PCM16 little-endian. Build worklet TypeScript thành module JS riêng cho trình duyệt; micro cần HTTPS hoặc localhost. Tách Next.js Live khỏi frontend upload cũ và Gradio. |
| WebSocket ingress | FastAPI (Starlette WebSocket) + Uvicorn, `asyncio` | Một kết nối cho một phiên. Nhận audio nhị phân, nhận lệnh JSON `start` / `stop`, trả JSON cùng socket. Kiểm tra thông số, độ dài frame, tổng thời lượng và giới hạn tải trước khi nhận thêm. Có thể diễn giải PCM16 bằng NumPy (`<i2`), rồi chuẩn hóa cửa sổ về `float32` trong `[-1, 1]` để gọi ASR. Không cần FFmpeg trên luồng PCM thô. |
| Bộ đệm vòng / cửa sổ | NumPy và bộ chỉ mục theo số mẫu | Giữ pre-roll và đoạn chưa chốt theo từng phiên, chụp cửa sổ độc lập cho worker. Dùng số mẫu 16 kHz để theo dõi biên audio, không cắt dựa vào số chữ. Đặt trần bộ nhớ và quy tắc xử lý đoạn nói vượt giới hạn. |
| VAD / kết đoạn | Silero VAD + ONNX Runtime CPU | Gom đủ mẫu cho frame VAD (ví dụ 512 mẫu ở 16 kHz với model đang dùng), giữ state/context riêng theo phiên, thêm pre-roll và ngưỡng im lặng. [`longform.py`](../../src/phowhisper/longform.py) hiện dùng VAD trên waveform có sẵn; không gọi `get_speech_timestamps()` trên từng gói WebSocket vì cách đó không giữ trạng thái liên tục. Không xóa mọi khoảng im lặng trước khi gửi ASR. |
| Lập lịch decode | `asyncio` + hàng đợi hữu hạn và worker inference riêng với event loop | Tạo `update` định kỳ và `flush` khi kết đoạn. Chỉ giữ yêu cầu partial mới nhất nếu worker đang bận, không gộp bỏ lượt final. Bắt đầu một lượt decode đang chạy trên mỗi phiên, giới hạn tổng tải; đưa cả việc đọc hết generator `segments` ra khỏi event loop. |
| PhoWhisper-small và detokenizer | faster-whisper + CTranslate2 + artifact PhoWhisper-small CT2 | faster-whisper đảm nhiệm Log-Mel, tokenizer/detokenizer và trả text; CT2 chạy encoder/decoder. Không tự triển khai Transformer hoặc viết service detokenizer riêng. Tái sử dụng `get_model()` hoặc cấu hình loader ở [`pipeline.py`](../../src/phowhisper/pipeline.py); adapter Live có thể đặt cấu hình decode riêng để đo. Giữ `vi`, `transcribe`, tắt timestamp từng từ lúc đầu; thử CPU INT8 và CUDA FP16 trên máy mục tiêu. |
| Trạng thái đoạn / giao diện | Python + TypeScript reducer + JSON Schema dùng chung | Sinh kiểu hoặc giữ type/validator đồng bộ với schema; kiểm tra payload ở runtime bằng validator TypeScript và Python, thêm fixture test chung. `segment_id` và `revision` giúp thay partial đúng đoạn, khóa sau `final`. `stop` gửi sau audio cuối; UI đợi `completed`, không đóng ngay sau `final` của một đoạn. |
| Đóng gói và vận hành | Next.js static export, CloudFront + S3, Cognito, ALB + ECS Fargate | Tách domain frontend và WSS. Docker image Live độc lập với Lambda; warm-up model, đo CPU INT8 trước và chuyển sang ECS EC2 GPU nếu cần. Cấu hình timeout/heartbeat và metric độ trễ/hàng đợi; không log audio hoặc transcript. |

## UI và hợp đồng WebSocket v1

- **Next.js:** trang Live hiển thị trạng thái micro/kết nối, nút Bắt đầu/Dừng, chữ tạm và chữ đã chốt. Khi bấm Dừng, hiển thị *Đang chốt* đến `completed`; với mất mạng thì giữ các `final` đã nhận, đánh dấu đoạn tạm chưa hoàn tất. Không nối chữ tạm cũ vào phiên mới.
- **Client → server:** `start` JSON gồm `v: 1`, `access_token` và `audio_format` (PCM16 LE, mono, 16 kHz); sau `ready` mới gửi binary audio. `stop` là JSON gửi sau gói audio cuối. Không dùng query string cho token.
- **Server → client:** `ready` trả ID phiên và giới hạn; `partial`/`final` mang `segment_id`, `revision`, `text`; `completed` báo kết thúc cả phiên. `error` có mã máy đọc được và UI hiển thị thông báo tương ứng. `final` và `completed` là hai sự kiện khác nhau.
- **Cấu trúc code dự kiến:** `web/` chứa UI, audio client, worklet và reducer; `protocol/` chứa JSON Schema và fixture chung để hai phía kiểm thử tương thích. TypeScript không kiểm tra JSON đến qua mạng ở runtime: cần validate schema ở cả client và FastAPI. Chỉ dùng binary cho audio, JSON cho điều khiển/kết quả.

## Lộ trình hoàn thiện

### 1. Chốt mốc và giao thức

- Đo ngoại tuyến trên cùng artifact, lưu digest, thiết bị và cấu hình. Có thể đối chiếu trải nghiệm với WhisperLive.
- Chốt PCM16 mono 16 kHz và fixture giao thức. Ví dụ: `{"type":"partial","segment_id":3,"revision":2,"text":"Hôm nay mình"}`.

### 2. Xây lõi phiên và thử với model thật

- Tập trung bộ đệm, VAD và lịch giải mã trong `src/phowhisper/streaming.py`. Dùng model giả để thử pre-roll, tràn bộ đệm, hết lời, `stop`, kết quả muộn và cách ly hai phiên.
- Phát PCM lại theo tốc độ thu thật. Thử nhịp 500–800 ms, ngưỡng im lặng 500–800 ms và beam 1; đây là thông số thăm dò. Xác minh không bỏ phần đuôi hoặc tích tụ hàng đợi.

### 3. Nối trình duyệt

- Thêm `streaming_server.py` và app Next.js/TypeScript riêng, ví dụ `web/`; giữ frontend upload. Tách worklet, client WebSocket và reducer để kiểm thử.
- Thử 44,1/48 kHz, dừng giữa câu, mất mạng, im lặng và nói liên tục. Với câu quá dài, ưu tiên cắt ở khoảng ngừng; dùng giới hạn cứng nếu cần và đo lỗi ranh giới.

### 4. Đánh giá và triển khai thử

- So ngoại tuyến/Live trên cùng audio và model: p50/p95 đến `partial` đầu, độ trễ `final`, số lần chữ tạm đổi, WER/CER giữ dấu, CPU/GPU. Thử giọng vùng miền, số, tên riêng, nhiễu và hội thoại dài.
- Nếu riêng Live sai, sửa VAD, cửa sổ và cách chốt trước. Chỉ thử LoRA khi cả hai sai có hệ thống trên cùng lĩnh vực.
- Đóng gói runtime và CT2 riêng, báo lỗi sớm nếu không nạp được, kiểm thử tải trước khi mở rộng. Xác nhận hàng đợi hữu hạn, giải phóng bộ nhớ khi ngắt và trả lỗi rõ khi đầy tải.

## Hình tham khảo đã kiểm tra

| Nguồn | Hình nên xem | Dùng để tham khảo |
| --- | --- | --- |
| [WhisperLiveKit — Architecture](https://github.com/QuentinFuxa/WhisperLiveKit/tree/edcbaef02f386d4774f978e4a87e59029337d045#architecture) | [Ảnh kiến trúc PNG](https://raw.githubusercontent.com/QuentinFuxa/WhisperLiveKit/edcbaef02f386d4774f978e4a87e59029337d045/architecture.png) | Gần nhất với sơ đồ hệ thống: WebSocket, audio processor và stream state riêng, lõi nhận dạng dùng chung. Đây là dự án khác với Collabora WhisperLive. |
| [Macháček et al. — Turning Whisper into Real-Time Transcription System](https://aclanthology.org/2023.ijcnlp-demo.3/) | [Hình 1, trang 2 của PDF](https://aclanthology.org/2023.ijcnlp-demo.3.pdf#page=2) | Ba lượt cập nhật liên tiếp với audio buffer, prompt và LocalAgreement. Minh họa vì sao phần chưa ổn định có thể thay đổi giữa các lượt decode. PhoWhisperLive MVP trong hình chưa sử dụng LocalAgreement. |
| [Simul-Whisper: Attention-Guided Streaming Whisper with Truncation Detection](https://arxiv.org/abs/2406.10052) | [Hình 1, trang 2 của PDF](https://arxiv.org/pdf/2406.10052#page=2) | Một hướng khác: dùng cross-attention để quyết định khi nào phát token và xử lý từ bị cắt ở biên. Không phải kiến trúc đang đề xuất cho repo. |

Nếu cần đối chiếu **đúng Collabora WhisperLive**, xem [README](https://github.com/collabora/WhisperLive) và [backend faster-whisper](https://github.com/collabora/WhisperLive/blob/209fc24911415930d166d3b405065f97b0f9b5ad/whisper_live/backend/faster_whisper_backend.py). README hữu ích cho cách chạy server/client và nạp CT2 tùy chỉnh; các ảnh nổi bật là thumbnail demo, không phải hình kiến trúc bao quanh Whisper.

**Chú thích gợi ý khi trình bày:** *Kiến trúc mức hệ thống của PhoWhisperLive. Dịch vụ nhận audio liên tục, lập lịch giải mã lại cửa sổ bằng PhoWhisper-small và gửi văn bản tạm hoặc đã chốt cho client.*
