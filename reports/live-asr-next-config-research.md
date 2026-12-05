# Nghiên cứu cấu hình ASR tiếp theo cho PhoWhisper Live

**Ưu tiên:** so PhoWhisper-medium với Small trên cùng các đoạn PCM trước. Nếu Medium tốt hơn nhưng không đạt độ trễ Live, thử chép lại sau Stop như một bước riêng. Nếu nút thắt là tốc độ partial hoặc các phiên đồng thời, so thêm một model có streaming thật. Đây là nghiên cứu nguồn sơ cấp; chưa tải model, chạy benchmark mới, hay đổi mặc định.

## Vì sao đổi hướng

[Đối chứng đã chạy](live-asr-configuration-roundup.md) không cho thấy cải thiện lặp lại khi chỉnh hangover, threshold, pre-roll, beam, prompt hoặc precision. Tắt riêng khử nhiễu có tín hiệu trên một bản ghi, chưa được xác nhận trên nhiều mic. CPU FP32 làm p95 CT2 tăng và timeout ở cả hai phiên thử tải, nên không dùng để đánh giá Medium. Đừng lặp lại fine-tune LoRA với công thức đã loại, cũng đừng dùng các clip ngắn từng chấm làm holdout mới.

## 1. Đổi checkpoint với ít nhiễu nhất

[VinAI](https://github.com/VinAIResearch/PhoWhisper#model-download--wer-results) công bố Small 244M và Medium 769M tham số. WER Small → Medium trên bốn bộ của họ: Common Voice tiếng Việt 11,08% → 8,27%; VIVOS 6,33% → 4,97%; VLSP 2020 Task 1 15,93% → 14,12%; Task 2 32,96% → 26,85%. Large (1,55B) lần lượt đạt 8,14%, 4,67%, 13,75%, 26,68%: lợi ích thêm so với Medium nhỏ hơn trên bốn bộ đó. Đây là số của tác giả trên benchmark của họ, không phải kết quả social hay WebSocket của repo.

Giữ [Small](https://huggingface.co/VinAI/PhoWhisper-small) làm A; lấy [Medium chính thức (BSD-3-Clause)](https://huggingface.co/VinAI/PhoWhisper-medium) làm B, pin revision và [chuyển cùng đường CT2 Whisper](https://opennmt.net/CTranslate2/guides/transformers.html#whisper). Xác nhận artifact, warm-up, compute type và RAM thực tế; hỗ trợ conversion không bảo đảm chạy nhanh trên host. Cả hai CPU INT8, cùng thread budget, PCM, danh sách cửa sổ VAD, tiếng Việt, beam 1, không prompt; so WER/CER gộp và theo nguồn, số lỗi từng clip, CT2 p50/p95 và RSS. Không thay `final` đã khóa: nếu thử chép lại bằng Medium sau Stop, hiển thị **một bản chép riêng**, có đồng hồ Stop → bản cải thiện và giới hạn tải riêng. Không gắn Medium lên đường partial khi mới có kết quả offline.

## 2. Kiểm tra độ trễ mà không đổi trọng số

`pipeline.py` dùng beam 1 nhưng không chỉ có greedy: `temperature=[0,.2,.4,.6,.8,1]`, `best_of=5`. [Nguồn Faster-Whisper v1.2.1](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/transcribe.py) cho thấy retry khi tỷ lệ nén hoặc log probability không đạt, và nhánh temperature dương lấy mẫu với `best_of`. Đây là một giả thuyết cụ thể cho tail latency, chưa biết có phải nút thắt tại repo. Đếm lượt fallback và thời gian trước; sau đó A/B **chỉ partial dùng temperature=0** so với mặc định, giữ final như cũ. Đo partial bị thiếu, first visible, churn và độ trễ p95 ở 1/2 phiên. Không tắt fallback của final mà chưa đo accuracy; tắt retry có thể làm nháp kém hơn.

Nếu chữ nháp nhảy nhiều nhưng final ổn, so **tiền tố chung qua hai lần cập nhật** với hiển thị ngay, trên cùng trace partial. Đây là biến thể nhẹ lấy ý tưởng từ [Whisper-Streaming / LocalAgreement](https://arxiv.org/abs/2307.14743), không mang toàn bộ thuật toán upstream vào CT2. Đo first visible và first stable riêng: chờ đồng thuận có thể giảm sửa chữ nhưng chậm ổn định. [AlignAtt/SimulStreaming](https://github.com/ufal/SimulStreaming) dùng thêm thông tin attention, không phải một cờ CT2 có sẵn.

## 3. Đối chứng khác họ model

- **ChunkFormer-RNNT-Large-Vie:** [card](https://huggingface.co/khanhld/chunkformer-rnnt-large-vie) ghi 113M, CC BY 4.0. Thử decode cùng các final window trước để xem có sửa lỗi từ vựng không. Không coi ví dụ file hoặc masked limited-context là native streaming. [Hướng dẫn ONNX của tác giả](https://github.com/khanld/chunkformer/blob/main/examples/onnx/README.md) liệt kê một checkpoint Small riêng cho cache-aware `StreamingSession` với cấu hình đã train `chunk/left/right=8/60/0`; truy cập card của checkpoint Small chưa xác minh được, không gán license Large cho Small.
- **Zipformer-30M-RNNT-Streaming-6000h:** [card và tệp](https://huggingface.co/hynt/Zipformer-30M-RNNT-Streaming-6000h/tree/main) đưa các mức chunk 16/32/64; dùng 32 trước rồi mới thử 16 nếu chậm. Xác minh export và CPU runtime; đừng dùng một bản INT8 của checkpoint non-streaming để suy ra kết quả streaming. Card ghi CC BY-NC-ND 4.0: chỉ xem như đối chứng nghiên cứu, xác minh quyền trước khi dùng/redistribute. Card có liệt kê FLEURS và VietMed trong nguồn train, nên không coi chúng là holdout độc lập cho Zipformer. Con số compute của tác giả không phải latency trên Chrome.

## Chốt phép đo

1. Chạy Small ↔ Medium trên cùng các đoạn đã khóa; dùng FLEURS/VietMed cũ làm regression, bổ sung lời nói tự nhiên dưới 5 phút có bản chép được kiểm, chia theo bản ghi/người nói cho vòng chọn. Đừng chọn theo một clip hoặc dùng output của model làm reference.
2. Chỉ đưa ứng viên có tín hiệu gain lặp lại vào replay một và hai phiên. Báo lỗi/mất partial/final, queue/decode, RSS, WER/CER của phiên hoàn tất và thống kê lỗi phiên riêng, không bỏ qua lỗi. Đo bằng mốc nói độc lập cho [ngưỡng beta](https://github.com/apase95/PhoWhisper-Live/issues/9): Chrome onset→visible partial p95 ≤2 s, speech end→visible final ≤1,5 s; Stop→Completed khác đồng hồ. Ngưỡng Live–offline +2 điểm WER kiểm trên cùng checkpoint; không thay cho phép so Medium–Small.
3. Không fine-tune hoặc đổi mặc định nếu gain không lặp lại hoặc chậm quá. Nếu cần ưu tiên demo, giữ Small Live; dùng Medium post-Stop chỉ khi cải thiện rõ và thời gian chờ chấp nhận được. Đưa native streaming lên trước nếu phép đo cho thấy queue/decode lặp là nguyên nhân chính.
