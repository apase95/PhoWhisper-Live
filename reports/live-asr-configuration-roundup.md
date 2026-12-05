# PhoWhisper Live — tổng hợp cấu hình ASR và kết quả

**Thứ tự ưu tiên padding cho vòng xác nhận:** **`100/100` → `200/200` → `0/0` ms** (đầu/cuối của cửa sổ final). Đây là thứ tự ưu tiên thử và lựa chọn, **không** phải chuỗi fallback lúc chạy. `0/0` vẫn là baseline và cấu hình production cho đến khi có đủ bằng chứng độc lập để đổi mặc định.

**Runtime hiện tại:** PhoWhisper-small CT2 CPU INT8, partial/final beam 1, Silero ngưỡng 0,50 và khoảng nghỉ 640 ms, pre-roll 256 ms, trần 20 giây. Không bật prompt từ final trước, không đổi thiết lập Chrome mặc định, không fine-tune trong các vòng đánh giá Live. Không dùng kết quả một clip để tuyên bố đạt pilot.

## Cách đọc số liệu

- **WER/CER thấp hơn là tốt hơn**; kết quả gộp tính theo tổng edit trên tổng token/ký tự, không lấy trung bình phần trăm từng file. Exact match (khớp cả câu) không phải `1 − WER`.
- Giữ quy tắc `live-beta-v1` cho các phép đo mới: giữ dấu tiếng Việt và ý nghĩa của dấu trong số. Báo cáo lịch sử có thể dùng scorer, reference, tập mẫu, engine và phần cứng khác. **So các hàng trong cùng phép thử**, không xếp hạng các vòng khác nhau dựa vào một cột WER.
- **Latency CT2 p95** là thời gian giải mã một đoạn final sau warm-up. **Stop → Completed** là đồng hồ client sau nút Stop, còn **speech end → visible final** cần mốc lời nói độc lập. Các phép đo dưới đây chưa xác nhận được ngưỡng Chrome trong [quyết định Live beta](https://github.com/apase95/PhoWhisper-Live/issues/9).
- Cấu hình đã thử không tự động trở thành mặc định. Audio, tham chiếu người dùng, dự đoán và ảnh riêng không nằm trong Git. Đường dẫn `/.shared/...` và `/data/...` tính từ gốc dự án, chỉ có trên máy local.

## 1. Offline, giải mã và rescoring trước Phase Live

| Cấu hình đã thử | Kết quả trong cùng phép đo | Kết luận / bằng chứng |
|---|---|---|
| Native public / CT2 public-style / CT2 VAD/chunked trên 2 audio social có nhãn người dùng sửa | WER/CER lần lượt **16,43/12,25%**, **15,89/12,04%**, **14,79/10,10%**. CT2 public-style nhanh nhất, median 23,18 s; VAD/chunked median 26,65 s. | Audio 332–341 s, ngoài mục tiêu <5 phút; giữ làm bằng chứng lịch sử, không gộp benchmark mới. [Social2](social2-human-benchmark-20261116.md) |
| PhoWhisper-base / small, fast / GPT-2 rescoring | VietMed100 cũ: WER **19,62/18,12%** cho Base; **15,86/15,07%** cho Small. Small p95 theo mẫu **1,03 → 2,65 s**. | Gain phụ thuộc dữ liệu và chậm hơn. [VietMed100 fast/rescore](vietmed100-base-small-fast-rescoring-20261109.md) |
| Greedy, beam top-1, GPT-2, PhoBERT, oracle N-best | FLEURS60 Test WER **19,44% / 18,55% / 17,52% / 17,52% / 16,85%**. Oracle dùng reference nên chỉ là chẩn đoán, không triển khai. Grid beam 5/10/15 và LM alpha/length bias cho gain nhỏ, không đồng đều. | [FLEURS60](benchmark-results-fleurs60.md), [grid GPT-2](gpt2-optimization-fleurs60.md), [general-content](fleurs-general60-benchmark.md) |
| Small public fast vs GPT-2, Viet-BUD500 | WER **9,49 → 7,85%**, CER **6,49 → 5,82%**, p95 **0,69 → 1,53 s**. | Không giả định rescoring luôn tốt hơn; nhánh native/GPT-2 không còn là mặc định CT2. [Viet-BUD500](phowhisper-small-public-modes-vietbud500-20261110.md) |
| Tiếp nối ngữ cảnh trên audio dài, các mode fast/standard lúc đó | Quan sát lặp kéo dài; không có reference đúng policy để báo WER/CER trong phép thử lịch sử. | [Thử nghiệm ngữ cảnh cũ](previous-context-ThuanLoi5-20261111.md) |
| CT2 long-form CUDA FP16, sửa bất thường timestamp và chunk | Hai clip kiểm tra 03/07 hoàn tất: WER/CER gộp **17,97/10,84%**. Đây là sửa lỗi runtime, không phải matched gain do trọng số. | [CT2 migration và long-form](ct2-0307-repair-20261117.md), [artifact và VietMed](ct2-vietmed100-20261116.md) |
| CT2 VAD/chunked, beam 1 → 5 | Ba clip dài: WER giảm **0,219 điểm**, CER giảm **0,156 điểm**, tăng thời gian; một clip tệ hơn WER. | Giữ beam 1. [Beam 1/5](beam1-vs5-3samples-20261117.md) |
| CT2 decode controller: confidence/retry/rerank | Ba clip khó: WER **27,2454 → 27,2685%**, CER **17,5021 → 17,5192%**, thời gian **+7,65%**. | Tắt. [Decode controller](decode-control-worst3-20261117.md) |
| Sửa bản chép tham chiếu, kiểm toán số và rubric | Có thể đổi điểm trên cùng dự đoán; **không phải cải thiện model**. | [Chuẩn hóa](reference-normalization-fleurs60.md), [kiểm toán số](numeric-metric-audit-fleurs60.md), [kiểm tra nghe](human-review-benchmark-fleurs60.md), [long audio](long-audio-benchmark.md) |

## 2. Fine-tune và các lượt LoRA đã thử

| Lượt | Thiết lập chính | Kết quả và quyết định |
|---|---|---|
| Pilot `run-01`, 240/54/54 | 2 epoch, 224 s, chưa phải lượt một giờ; chọn epoch 1 theo Validation | Test WER/CER **5,51/4,10% → 5,88/4,49%**, khớp câu **62,96 → 59,26%**. Không chọn adapter. |
| `expanded-v2/run-60m`, 2.400/100/100 | Không ViMD/augmentation; VIVOS + Viet-BUD500 cân bằng theo số clip. Decoder q/v LoRA r4, α8, dropout 0,05, FP16; seed 42, batch 4×2, LR `1e-4`; 14 epoch tối đa, early stop patience 3 và tối thiểu 0,1 điểm WER | Dừng ở epoch 4, 1.200 update; chọn epoch 1 (`checkpoint-300`), vòng trainer ~23m53s. Val WER epoch 0→4: **5,50 / 41,03 / 56,80 / 48,71 / 48,21%**. Test **8,38/5,37% → 29,89/23,43%**; VIVOS WER **6,93 → 50,10%**, Viet-BUD500 **9,96 → 7,79%**. Loss giảm không đồng nghĩa nhận dạng tốt. |
| Đối chứng hệ số LoRA, 24 Validation | Đóng góp 0%, 25%, 50%, 100%, cùng audio và decode | WER VIVOS **0,00 / 0,00 / 0,52 / 63,73%**; 100% gây lại lỗi. Nhãn VIVOS chữ hoa làm loss teacher-forced khác lớn nhưng không phải nguyên nhân duy nhất đã chứng minh. |
| Ablation A/B/C, 128 Train/24 Val/8 Train probe | 20 epoch mỗi biến thể, r4/α8/dropout 0,05, 320 update. A nhãn gốc LR `1e-4`; B chỉ hạ chữ hoa Train VIVOS, LR `1e-4`; C nhãn như B, LR `3e-5` | WER tốt nhất **1,33% / 1,00% / 1,33%** so với base **1,33%**. A lên **21%** tại epoch 10; B/C ≤1,67%, nhưng không qua điều kiện cải thiện gộp và không làm nguồn nào tệ hơn. |
| B epoch 5, toàn bộ 100 Validation | Không train lại, cùng decode | WER/CER **5,50/4,33% → 6,34/4,74%**, khớp câu **66 → 61%**. Cả hai nguồn kém hơn. |
| Nhãn B + LR `3e-5`, 100 Validation qua từng epoch | 5 epoch, 80 update, 7m25s tính cả chấm | WER **5,75%** cả năm epoch so với base **5,50%**; CER **4,41%** so với **4,33%**, chọn epoch 1 do hòa giữa adapter. Không chạy thêm một giờ. |

Bằng chứng local: `/data/pilot-live/run-01/test-summary.json`, `/data/pilot-live/expanded-v2/run-60m/{epoch-metrics.csv,test-summary.json,diagnosis-validation.json}`, `/data/pilot-live/expanded-v2/ablation-v1/{summary.json,full-validation.json}`, `/data/pilot-live/expanded-v2/B-low-lr-full-val/run/epoch-metrics.csv`. Những tài liệu [pilot ViMD](kaggle-colab-vimd-lora-pilot-20261117.md) và [nguồn LoRA dưới 10 giờ](lora-under10h-datasets-20261117.md) là kế hoạch/khảo sát, không gán kết quả đã chạy. Test từng mở không dùng lại để chọn adapter.

## 3. Phase Live: WebSocket, VAD, beam và Chrome

**Baseline:** Chrome AudioWorklet → PCM16 little-endian mono 16 kHz → Silero frame 512 mẫu (32 ms), ngưỡng 0,50; pre-roll 8 frame (256 ms), khoảng nghỉ 20 frame (640 ms), trần 625 frame (20 s), partial mỗi 24 frame có tiếng nói (768 ms). CT2 tiếng Việt/`transcribe`, beam 1, context ngoài đoạn tắt. Bộ lọc Chrome mặc định. CPU INT8 trong các đối chứng local bên dưới.

| So sánh | Kết quả chính | Quyết định / file |
|---|---|---|
| Offline cùng PCM vs Live, clip tiếng Việt đã duyệt 84,7 s | WER/CER **25,81/20,93% → 11,29/6,18%**, 11 final trên lượt replay được duyệt. | Có clip Live tốt hơn offline, không suy rộng. `/.shared/handoff/live-final-review/replay-real.json` |
| Offline vs Live trên 3 FLEURS dài, 1/2 phiên | Lượt hoàn tất: offline **22,70% WER**, Live **25,15% WER**. Lượt đầu tải 2 phiên rớt 1/3; một lượt lặp 3/3 nhưng thiếu 1 partial; lượt kiểm sau khác đủ 3/3. Chrome luồng ghép 95,54 s nhận 23 final; PCM→partial **5,60 s**, Stop→completed **4,08 s**. | Live cao hơn offline **2,45 điểm WER** trên nhóm này; không kết luận p95 onset/end. `/.shared/handoff/live-aws-prep/`, `/.shared/handoff/live-final-review/replay-fleurs-two.json` |
| Hangover 640 → 960 ms | WER dev 12 clip **14,78 → 13,82%**; holdout 7 clip **12,62 → 12,96%**, edit gần biên **8 → 5**. Hai phiên thử tải 960 ms có 2/2 partial, baseline 1/2, mẫu quá ít. | Giữ 640 ms. `/.shared/handoff/live-accuracy-config/config-ab.json` |
| Beam final 1 → 3 (partial vẫn 1) | WER dev **14,78 → 15,16%**; không sang holdout. Clip xã hội riêng **12,37 → 11,83%** nhưng CER nhích xấu; không dùng để chọn. | Giữ beam 1. `/.shared/handoff/live-accuracy-config/load-full-beam3.json` |
| PCM Chrome mặc định vs yêu cầu tắt AEC/NS/AGC | Trên một lượt chụp full audio: WER/CER **12,37/7,06% → 9,68/5,30%**; waveform correlation **0,265 → 0,997**. Chrome đổi cả sample rate/số kênh; chưa chứng minh do một bộ lọc cụ thể. | Giữ default. `/.shared/handoff/live-accuracy-config/browser-audio-accuracy.json` |
| Cắt sớm ở khoảng nghỉ cuối cửa sổ 20 s | 6 FLEURS mới và clip thật không chạm trần: điểm không đổi. Probe đã nén khoảng nghỉ: điểm cắt đầu **20,00 → 18,05 s**, loại hard cut, probe không chấm WER. | Có tác dụng cơ chế, chưa chứng minh gain. `/.shared/handoff/live-boundary-context/boundary-stress.json` |
| Prompt 160 ký tự từ final trước của cùng phiên, chỉ cho final | FLEURS mới **19,30/10,52% → 20,18/10,62%**; clip tiếng Việt đã duyệt **12,37/6,43% → 15,05/7,82%**. Tải 2 phiên p95 Stop→completed (2 quan sát/cấu hình): base **2,44 s**, cắt sớm **3,06 s**, prompt **2,96 s**; đủ cả partial/final. | Không bật prompt. `/.shared/handoff/live-boundary-context/{summary.csv,replay-summary.csv}` |

### So Chrome từng tùy chọn (một nguồn gốc + nhiễu hồng 12,89 dB)

| Cấu hình Chrome | WER/CER gốc | CT2 p95 gốc | WER/CER có nhiễu | CT2 p95 có nhiễu |
|---|---:|---:|---:|---:|
| Mặc định | 11,83/6,94% | 2,08 s | 13,44/7,44% | 2,06 s |
| Chỉ yêu cầu tắt AEC; thực tế Chrome tắt cả NS/AGC | 9,68/5,17% | 1,60 s | 10,22/6,56% | 2,03 s |
| Tắt **riêng** AEC, giữ NS/AGC bật | 13,44/7,82% | 1,57 s | 12,90/7,44% | 1,66 s |
| Tắt riêng khử nhiễu NS | 11,29/6,68% | 1,95 s | 9,68/5,80% | 1,61 s |
| Tắt riêng tự chỉnh âm lượng AGC | 10,75/5,42% | 2,09 s | 13,98/7,69% | 1,99 s |
| Tắt cả ba một cách tường minh | 10,22/6,56% | 1,62 s | 10,75/5,93% | 1,71 s |

E2E thật trên một clip tổng hợp ngắn: Stop→Completed **448 ms** mặc định so với **504 ms** khi tắt NS, 3 final mỗi lượt. Đây không phải cùng audio với bảng WER/CER. NS-off là tín hiệu cần nhân rộng, không nên tắt trên toàn bộ mic. File: `/.shared/handoff/live-capture-latency/{summary.csv,capture-ab.json}`.

## 4. Dữ liệu mới và thiết kế vòng kiểm chứng này

- Nguồn: [VietMed dataset card](https://huggingface.co/datasets/leduckhai/VietMed), [paper](https://arxiv.org/abs/2404.05659), split `test`, revision `f302146de79c5cbd6a7d14400fefa2c8cfda7738`. Dataset card ghi MIT và tác giả đã sửa lỗi audio–transcript ở bản cập nhật 10/2026; không ngụ ý quyền riêng của từng audio đã được kiểm hoặc khớp từng lời đã được xác nhận trong vòng này.
- Đã tải shard test; trích **9 clip** PCM mono 16 kHz từ **podcast, talkshow, điện thoại** (3 mỗi nhóm), ưu tiên nhiều nguồn/người nói. Loại ID đã nằm trong benchmark `vietmed100` và bản trùng hash trong manifest; một số clip vẫn có thể dựa trên cùng recording. Đây là **đối chứng lời nói tự nhiên chuyên ngành**, không phải bộ gold cho toàn bộ social.
- Thêm **4 FLEURS đối chứng đã đo** và **1 bản clip tiếng Việt đã duyệt có tham chiếu đã khóa**; báo riêng, không gộp ba nguồn để chọn cấu hình. Giữ local: `/.shared/handoff/live-config-roundup/{manifest.json,vietmed-audit.json,vietmed/}`. YODAS mới sàng metadata; ViMD news có hạn chế quyền; VietSuperSpeech nhãn ASR chưa kiểm; không đưa các nguồn đó vào WER mới.

Ba thay đổi mới, **mỗi lần một yếu tố**: Silero ngưỡng **0,50→0,35** để bắt âm đầu yếu hơn; pre-roll **256→512 ms** để giữ thêm ngữ cảnh trước onset; CPU **INT8→FP32** với cùng artifact và **chính xác cùng các cửa sổ PCM** để đối chứng mất chính xác do lượng tử hóa. Giữ beam 1, VAD hangover 640 ms, prompt tắt, không turn on late-gap. Xem [Silero VAD](https://github.com/snakers4/silero-vad) và [CT2 quantization](https://opennmt.net/CTranslate2/quantization.html). Đây là giải mã final-window cô lập, chưa phải replay E2E hay benchmark model lớn hơn.

### Kết quả cô lập trên cùng audio

| Cấu hình | VietMed 9 — WER/CER | Latency CT2 p95 VietMed | FLEURS 4 — WER/CER | clip tiếng Việt đã duyệt — WER/CER |
|---|---:|---:|---:|---:|
| **Mặc định: threshold 0,50, pre-roll 256 ms, INT8** | **11,86/7,29%** | **2,38 s** | **25,17/12,36%** | 12,37/6,43% |
| Threshold 0,35 | 12,25/7,57% | 2,59 s | 25,87/12,67% | 9,68/5,93% |
| Pre-roll 512 ms | 12,65/7,76% | 2,49 s | 27,27/14,06% | **9,14/5,30%** |
| FP32, cùng các cửa sổ như mặc định | 12,25/7,38% | 3,90 s | 25,17/13,60% | 11,29/6,56% |

VietMed 9 clip dài **8–10 s**, tổng 81 s, đến từ **6 recording/8 người nói** theo metadata; không coi chín đoạn ngắn là chín người dùng độc lập. Chưa có bộ social thật dưới 5 phút đủ lớn; clip cá nhân chỉ chẩn đoán. P95 là của các cửa sổ final trong một lượt; không loại trừ dao động CPU hoặc sampling fallback. Với FLEURS chỉ là đối chứng cũ, không gọi là holdout mới.

### Replay WebSocket hai phiên, cùng hai clip VietMed

| Cấu hình | Phiên hoàn tất | WER trên cặp | p95 Stop → Completed |
|---|---:|---:|---:|
| INT8 mặc định | 2/2 | 16,67% | 3,00 s |
| Threshold 0,35 | 2/2 | 18,33% | 2,94 s |
| Pre-roll 512 ms | 2/2 | 16,67% | 3,84 s |
| FP32 | **0/2 — cả hai timeout** | Không so: transcript thiếu | Không có phép đo hoàn tất |

Ba cấu hình INT8 có partial và final ở cả hai phiên. Đừng dùng p95 hai quan sát làm SLA. FP32 p95 giải mã cô lập cao hơn INT8 khoảng **64%** trên VietMed và không qua smoke đồng thời; bỏ phương án đổi precision để chữa accuracy trên CPU này. Pre-roll dài và threshold thấp có lợi trên clip cá nhân nhưng không lặp lại ở hai nhóm đối chứng; **không đổi toàn cục**. Nếu cần mức cải thiện lớn, tiếp theo dùng **một checkpoint tiếng Việt khác hoặc lớn hơn** trên đúng PCM/cửa sổ, so WER/CER, bộ nhớ và p95 trước khi cân nhắc fine-tune. Danh sách hướng chưa kiểm chứng: [pretrained ASR/hybrid](pretrained-asr-hybrid-options-20261117.md).

Tái lập ở branch `live/accuracy-vad-precision`: `python -m benchmarks.live_vad_precision_ab MANIFEST OUTPUT --artifact-sha256 DIGEST` với model CT2 local và `PYTHONPATH=src:.`. Replay bằng `benchmarks.live_replay`; CLI local có opt-in `--vad-threshold 0.35`, `--pre-roll-frames 16`; dùng `PHOWHISPER_COMPUTE_TYPE=float32` cho đối chứng precision. Không bật các thử nghiệm trong Docker mặc định. Nhánh này qua 63 test Python và 11 subtest, gồm smoke offline rollback/long-form.

- Bảng đầy đủ theo podcast, talkshow, điện thoại và các đối chứng: `/.shared/handoff/live-config-roundup/summary.csv`
- Latency hai phiên và trường hợp thiếu kết quả: `/.shared/handoff/live-config-roundup/replay-summary.csv`
- Provenance và kiểm hash audio mới: `/.shared/handoff/live-config-roundup/vietmed-audit.json`
- Phép đo theo clip và thời gian mỗi cửa sổ: `/.shared/handoff/live-config-roundup/configs.json`

## 5. Partial một lượt giải mã và hướng wrapper nhẹ

Giữ Small INT8, beam 1, VAD và final nguyên trạng. Nhánh `live/partial-no-fallback` thêm `--partial-no-fallback` (opt-in, chỉ partial dùng `temperature=0`). Trên 29 cửa sổ partial từ bốn recording cố định, proxy benchmark đếm đúng 29 lượt gọi CT2 `generate` mỗi cấu hình, không có cửa sổ nào retry và không có bản nháp nào khác sau chuẩn hóa. p95 decode 1,675 s mặc định / 1,639 s tắt fallback; không suy ra cải thiện từ dao động này. Tải WebSocket hai phiên chạy theo thứ tự mặc định → tắt → tắt → mặc định: 4/4 phiên hoàn tất mỗi cấu hình, không thiếu partial/final, WER/CER final đều 16,67%/8,46%. P95 first partial tính từ đầu replay: 3,52–3,95 s mặc định và 3,38–4,10 s khi tắt; Stop→Completed tương ứng 3,33–4,89 s và 3,06–3,96 s. Mỗi range là hai lượt (hai clip/lượt); không phải p95 Chrome hay bằng chứng cải thiện ổn định. Peak RSS API khoảng 862 MiB; chưa kiểm toàn bộ ứng dụng trong giới hạn RAM 4 GB. Giữ mặc định và không nâng lên Medium.

**Wrapper được ưu tiên: chọn lại ứng viên trên cùng Small, không thêm model chạy thường trực.** Trước hết đo dư địa N-best trên các đoạn final khó. Tạo một tập ứng viên nhỏ (ví dụ tối đa ba câu) từ cùng CT2 và tính mức giảm WER tốt nhất nếu có đáp án chọn đúng (*oracle*, chỉ để kiểm tra trần cải thiện). Nếu oracle có lợi trên nhiều nguồn, mới thử giữ top-1 cho đoạn bình thường, và rerank đoạn bị gắn cờ bằng điểm acoustic chuẩn hóa độ dài cùng điểm lặp/điểm LM nhỏ (thử 4-gram hoặc GPT-2 đã có nếu còn đủ RAM). Chỉ chọn nguyên một ứng viên do ASR sinh; không để LM viết lại tên, số hay đoạn đã chốt. Chạy off-line trước và có đối chứng beam top-1 với cùng candidate pool; báo riêng WER/CER, tỷ lệ kích hoạt, p95/RSS và lỗi làm tệ hơn. Nếu real-time không có dư địa, làm bản chép riêng sau Stop, hoặc bỏ wrapper. GPT-2 lịch sử trên Small/Viet-BUD500 giảm WER 9,49→7,85% nhưng p95 0,69→1,53 s (khác dữ liệu/runtime, không suy sang Live). Heuristic retry/controller cũ cũng đã thất bại; không được dùng nó như bằng chứng mới.

**Khác với wrapper, ChunkFormer và Zipformer là ASR thay thế.** Có thể nạp từng model ở lượt độc lập để tránh giữ hai model trong bộ nhớ. ChunkFormer Large làm đối chứng nhận dạng trên cùng final windows; không giả định card offline chứng minh streaming. Zipformer streaming giữ trạng thái khi PCM đến thay vì giải mã lại cả cửa sổ; phù hợp làm đối chứng latency, nhưng checkpoint nghiên cứu có giấy phép hạn chế và có thể đã thấy FLEURS/VietMed. Xem [nguồn upstream](live-asr-next-config-research.md). Chưa tải/chạy hai model này và chưa tích hợp wrapper rerank.

- Đối chứng draft và số lượt CT2: `/.shared/handoff/live-partial-fallback/draft-comparison.json`
- WebSocket hai phiên, bốn lượt: `/.shared/handoff/live-partial-fallback/replay-default.json`, `/.shared/handoff/live-partial-fallback/replay-zero.json`, và hai file `replay-*-repeat.json` cùng thư mục.

## 6. Tổng hợp để chọn cấu hình: padding và các wrapper mới

Xem [bảng đối chiếu đủ 13 mục thời PhoWhisper-base và các phép đo Small](live-base13-wrapper-validation.md) để tra runtime Native/CT2, token timestamps, context, greedy/beam, padding, WSOLA, tone normalization, mel, N-best, Fast/Accurate, PhoBERT và gating. Mục §1–5 ở trên giữ bằng chứng cho LoRA, Chrome, VAD, precision và fallback. Không coi các kết quả đo khác test set/scorer là A/B trực tiếp.

| Ưu tiên xác nhận | Padding đầu/cuối final | VietMed WER/CER | FLEURS WER/CER | Clip chẩn đoán WER/CER | p95 final decode |
|---|---|---:|---:|---:|---:|
| **1** | **`100/100` ms** | **9,49/5,23%** | 21,35/10,29% | **10,75/6,31%** | 2,02 s |
| **2** | `200/200` ms | **9,49%** / 5,89% | 22,92/10,91% | 11,29/6,68% | **1,99 s** |
| **3 – baseline** | `0/0` ms | 11,86/7,29% | **19,27/9,19%** | 12,37/6,43% | 2,06 s |

Cùng 14 bản ghi/42 cửa sổ final, CPU INT8. `100/100` giữ WER VietMed của `200/200` với một nửa tổng padding và CER thấp hơn; **cả hai làm FLEURS kém hơn `0/0`**. P95 ≤2,5 s trong bảng là xử lý final cô lập, không phải speech-end→visible-final. Chưa triển khai tự động chọn padding, chưa đổi default và chưa đo Chrome hai phiên cho `100/100`.

| Nhánh đã thử | Kết quả / quyết định |
|---|---|
| Padding lệch `200/0`, `0/200` | Không vượt `100/100` trên VietMed và clip chẩn đoán; `0/200` tốt hơn `100/100` ở FLEURS nhưng vẫn kém mặc định. |
| Gate P200 cho đoạn ≤5 s | Chỉ bật ở 3/12 cửa sổ VietMed, WER 11,46% so với 9,49% khi luôn P200. Không giữ ngưỡng này. |
| WSOLA 0,9× và WSOLA + P200 | WSOLA riêng giảm WER clip chẩn đoán trong sàng lọc trước. Tổ hợp cải thiện FLEURS nhưng làm clip chẩn đoán xấu hơn (WER 15,05%, baseline 12,37%); không dùng toàn cục. |
| High-pass 70 Hz + P200 | WER tăng cả audio gốc (10,53→11,40%) và bản thêm ù 50 Hz (10,53→11,11%). Không bật. |
| Beam 5 top-1, đồng thuận top-3, chọn theo reference | Không thắng ổn định; reference selector chỉ đo dư địa, không triển khai. |
| GPT-2 chấm lại top-3 | WER 12,45→11,72% trên 4 clip; p95 2,08→2,29 s; talkshow kém đi. Không bật Live. |

**Chưa chạy:** hotwords/ngữ cảnh audio thật trước điểm cắt được hoãn; KenLM, RNNoise, CTC verifier, ASR thứ hai và so checkpoint được khảo sát, chưa có benchmark xác nhận. Xem [nghiên cứu cấu hình](live-asr-next-config-research.md) và [bảng wrapper](live-asr-wrapper-comparison.md). Bước sau chỉ so ba mức padding đã chốt trên audio độc lập; không dùng điểm nhóm cũ để điều chỉnh lại luật hay tuyên bố đạt pilot.
