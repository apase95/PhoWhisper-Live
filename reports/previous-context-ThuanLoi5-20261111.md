# Ngữ cảnh trước đó trên audio cá nhân — 2026-11-11

Đã chạy thật trên RTX 3050 Laptop (3.95 GB), CUDA 13.0, Torch 2.14.1,
Whisper 20250625. Audio giải mã 1.355.435 samples / 84,7146875 giây.
Checkpoint official PhoWhisper-small revision `a86b604c346caf7148c37512eafe783a16420adb`;
GPT-2 revision `65818d14816b42be09e2201933bf07106d9a2647`, offline FP32;
ASR FP16, seed 42, 4 threads, beam rescoring 5, alpha/beta/gamma
0.2/-0.02/-0.2, gate -0.020. Mỗi cell chạy process riêng, không giữ hai ASR
đồng thời. Load và một warmup cùng input đầu bị loại khỏi thời gian inference.

| Luồng | Trước: context off | Sau: context on | RTF trước → sau |
|---|---:|---:|---:|
| Fast native toàn file | 14,0784 s | 13,5493 s | 0,1662 → 0,1599 |
| Rescore tuần tự 28 s | 62,8548 s | 104,9063 s | 0,7420 → 1,2383 |

Fast dùng Whisper long-form với temperature fallback, chỉ đổi
`condition_on_previous_text`. Rescore phủ đủ file qua 4 đoạn (28/28/28/0,7146875 s),
chỉ truyền phần đuôi transcript đã chọn vào `DecodingOptions.prompt`, tối đa
223 token với model này. Đây **không phải** native long-form rescoring; flag fast
không thay đổi rescore. Public rescore vẫn chỉ xử lý cửa sổ đầu nếu gọi trực tiếp
với file dài. Prompt mặc định None giữ hành vi clip ngắn cũ.

Fast đổi 9 vùng từ, số từ 118 → 115. Rescore đổi 4 vùng, 187 → 275 từ
(SequenceMatcher, không chuẩn hóa). Quan sát định tính: rescore có prompt sinh
lặp kéo dài ở cuối, không nên bật mặc định cho audio dài. Fast thay đổi cách viết
một số thuật ngữ nhưng không đủ bằng chứng kết luận tăng độ đúng. Không có
reference nên WER/CER để null. Một lần chạy mỗi cell không chứng minh cải thiện
tốc độ; không có khoảng tin cậy. Native fast còn có dấu hiệu thiếu nội dung so
với transcript chunked; cần reference/nghe kiểm chứng trước khi dùng thực tế.

Lịch sử trong brief: fast 3,61945 s / rescore 10,08716 s trên cùng thời lượng,
nhưng decode độc lập từng đoạn, không phải matched baseline native fast;
runtime hiện tại cũng khác. Không thể quy chênh lệch lịch sử cho context.
Không có durable resume/VAD, fixed chunks có thể cắt giữa từ; context có thể
lan truyền lỗi và hallucination, đặc biệt đoạn cuối ngắn.

Artifacts riêng tư (ignored):
`outputs/benchmarks/previous-context-ThuanLoi5-20261111-complete/` chứa manifest,
SHA-256 audio/checkpoint/source/LM trước-sau, môi trường, peaks, timings,
transcripts từng đoạn, diff và `comparison.json`. Không chép transcript/audio
vào report. Lần thử đầu ở thư mục không có hậu tố `-complete` bị timeout 120 s;
không dùng làm kết quả. Lần chạy đầy đủ dùng timeout 600 s thành công.

Lệnh tái lập (thư mục output phải mới):
```bash
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_previous_context --audio data/benchmark/my-audio/ThuanLoi5.m4a --output-dir outputs/benchmarks/previous-context-new
```
