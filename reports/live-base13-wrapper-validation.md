# Đối chiếu 13 cải tiến thời PhoWhisper-base với PhoWhisper-small Live

**Ưu tiên đã chốt cho xác nhận: `100/100` → `200/200` → `0/0` ms.** Giữ `0/0` mặc định cho đến khi hoàn tất đánh giá độc lập.

Nguồn đúng danh sách 13 mục: `git show 9528aaf:docs/upgrade.md`. Chúng là 13 **cải tiến kỹ thuật**, không phải 13 model hay 13 ô A/B độc lập: có mục đổi runtime, thay scorer, chức năng UI và cờ giải mã. Kết quả Base là lịch sử Native PyTorch/Viet-BUD500, không trộn điểm số với Small CT2 trên corpus mới. Tổng hợp đầy đủ các vòng về sau: [Live roundup](live-asr-configuration-roundup.md); danh sách wrapper: [so sánh wrapper](live-asr-wrapper-comparison.md).

| # | Mục gốc | Bằng chứng và cách xử lý trong vòng này |
|---|---|---|
| 1 | Native PyTorch `.pt` FP16 | Không khôi phục runtime cũ: phép đo hiện tại khóa Small **CT2 CPU INT8**. [So runtime lịch sử](social2-human-benchmark-20261116.md). |
| 2 | Tắt token timestamp | Đã là baseline CT2 text-only. Base Viet-BUD500 Web/CLI báo 41,78→10,49% WER ở protocol lịch sử; không chuyển đảo timestamp thành wrapper hay đánh đồng với timestamp đoạn từ VAD. |
| 3 | Tắt ngữ cảnh trước | Đã là mặc định; [prompt final trước](live-asr-configuration-roundup.md#3-phase-live-websocket-vad-beam-và-chrome) làm xấu WER clip tiếng Việt đã duyệt 12,37→15,05%. |
| 4 | Greedy nhanh | Baseline beam 1 hiện có fallback; lượt 29 partial không kích hoạt retry, không thấy gain khi ép temperature 0. |
| 5 | Beam 5 | Base Test cũ 10,49→9,57% nhưng chậm hơn; thử lại Small beam 5 top-1 với temperature 0 và lấy top-3 thật. Cũng ghi rõ thay đổi temperature so với baseline Live. |
| 6 | Zero silence padding | Base thêm 200 ms/biên làm Test 10,49→11,99%. Thử đối chứng thêm 200 ms/biên với Small; không nhầm với pre-roll lấy từ audio thật. |
| 7 | WSOLA | Base Dev 1.0/0.9/0.8: WER 11,11/11,76/12,81%; thử 0.9x trên cùng final windows Small, tính cả thời gian FFmpeg. |
| 8 | Tone harmonization | Đổi quy tắc chấm/hiển thị không chứng minh model nghe đúng hơn; giữ `live-beta-v1` cố định. |
| 9 | Standard mel/phản chiếu padding | Mục đảm bảo parity cho Native pipeline; benchmark mới giữ nguyên Faster-Whisper feature extractor, không tự thay frontend. |
| 10 | Conservative N-best + GPT-2 | Base báo WER 8,32% với acoustic margin tại protocol cũ. Vòng này tạo các ứng viên CT2 thật, thử đồng thuận không LM, chọn theo tham chiếu chỉ để chẩn đoán và chạy lại GPT-2 guard nhẹ trên subset. Guard mới **không tái lập công thức acoustic margin Base**. |
| 11 | Fast/Accurate | Là cách đóng gói, không tự tăng accuracy. Kết quả nếu chậm chỉ cân nhắc làm bản riêng sau Stop, không đổi final đã phát. |
| 12 | PhoBERT PLL | Base challenger, giảm deletion nhưng chậm hơn; giữ kết quả lịch sử, chưa chạy lại PLL. |
| 13 | Dynamic acoustic gating | Base với GPT-2 ở θ=-0,020 bỏ qua 29,4% lượt LM, WER 8,33% so với 8,32% luôn rerank. Chưa tái chạy gate: thang acoustic score giữa runtime/beam không mặc định tương đương. |

Báo cáo nguồn lịch sử trong `/outputs/`: `viet-bud500-pytorch-benchmark-check.md`, `viet-bud500-time-stretch-benchmark-check.md`, `dev250-baseline-nbest-oracle-report.md`, `dynamic-acoustic-confidence-gating-report.md`, `matched-rescoring-disentanglement-report.md`. Rescoring trên Small trước đây cũng đã đo ở [Viet-BUD500](phowhisper-small-public-modes-vietbud500-20261110.md), nhưng không cùng PCM Live.

## Protocol đo mới

14 bản ghi đã khóa từ vòng trước: 9 VietMed podcast/talkshow/điện thoại, 4 FLEURS và 1 audio được duyệt. Cùng cửa sổ final từ Silero 640 ms, pre-roll 256 ms, cùng artifact pin hash. Đây là **regression/sàng lọc**, không phải holdout mới. Không dùng đề cương test để tạo hotwords. CT2 beam 5 giữ tối đa ba ứng viên, giữ top-1 đúng đường Faster-Whisper ở cùng tùy chọn và tôn trọng no-speech skip. Đồng thuận chọn câu có tổng khoảng cách edit đến ứng viên khác thấp nhất, tie giữ hạng gốc. Bộ chọn có reference quét từng cửa sổ, giữ các lựa chọn khác cố định; chỉ là kết quả **đạt được khi biết đáp án**, không phải exact oracle hoặc kết quả production. Độ trễ p95 theo cửa sổ gồm cả bước tiền xử lý/sinh ứng viên/chọn, không phải End→UI hoặc queue. Peak RSS theo tiến trình, không phải RAM cả máy hay thử áp trần 4 GB.

Không đưa LM vào Live: GPT-2 nạp CPU sau khi bỏ cache ASR, giữ nguyên ứng viên ASR, không đổi dãy chữ số dạng digit, chỉ đổi khi điểm trung bình token tăng đủ 0,3 (không fit theo reference). So với top-1 của đúng pool, không coi đó là tái lập acoustic gating lịch sử. Audio và tham chiếu giữ cục bộ.

## Kết quả CT2 thật — không nạp LM (14 recording, 36 cửa sổ)

| Cấu hình | VietMed WER/CER | FLEURS WER/CER | Clip được duyệt WER/CER | p95 VietMed |
|---|---:|---:|---:|---:|
| Beam 1 mặc định | 11,86/7,29% | 25,17/12,36% | 12,37/6,43% | 1,83 s |
| Đệm 200 ms mỗi biên | **9,49/5,89%** | 25,17/13,14% | 11,29/6,68% | 2,09 s |
| WSOLA 0,9× | 11,07/6,26% | 25,17/12,67% | **10,75/5,93%** | 2,23 s |
| Beam 5, temperature 0, top-1 của top-3 | 12,25/7,76% | 24,48/12,21% | 11,83/6,31% | 2,51 s |
| Chọn đồng thuận trên cùng top-3 | 11,86/7,57% | **23,78/11,90%** | 12,37/6,68% | 2,51 s |
| Chọn có reference (chẩn đoán, không chạy thật) | 11,07/7,10% | 20,28/10,97% | 8,60/4,92% | — |

36/36 cửa sổ có hơn một ứng viên khác nhau sau chuẩn hóa; peak RSS tiến trình khoảng 997 MiB. Đệm 200 ms hạ WER ở cả ba nhóm con VietMed: podcast 6,17→3,70%, talkshow 14,61→11,24%, điện thoại 14,46→13,25%. Nhưng FLEURS không giảm WER và CER tăng; kết quả này trái dấu với Base, nên **xác nhận trên ghi âm độc lập** trước khi đề xuất mặc định. WSOLA có lợi trên clip thật và VietMed gộp, nhưng podcast xấu đi (6,17→7,41%). Consensus chưa giải quyết cả ba nguồn. Reference selector cho thấy có dư địa rerank nhiều hơn ở một số nhóm, không phải cứ thêm LM là thu được mức đó.

## GPT-2 thật — sàng lọc tuần tự trên 4 recording

Dùng snapshot NlpHUST/gpt2-vietnamese `9c4c963999d8f0f03c741a08adfb21108e4ff59f` đã có sẵn local. Cùng pool CT2 trên 3 VietMed (mỗi nhóm một clip) + 1 clip được duyệt, GPT-2 đổi 6 đoạn. WER/CER gộp chỉ trong subset đó **12,45/6,84% → 11,72/6,67%**, p95 gồm sinh ứng viên và rescoring **2,08 → 2,29 s**, peak RSS khoảng **1,76 GiB** trong tiến trình Python dùng ASR rồi LM. Đổi hướng không đồng đều: talkshow **18,52→22,22% WER**, podcast và điện thoại không đổi, clip được duyệt **11,83→10,22%**. Không bật GPT-2 mặc định, không đo chung browser hoặc chứng nhận fit 4 GB. Latency cộng thời gian hai giai đoạn, không bao gồm thời gian nạp model/phiên hoặc queue.

**Quyết định:** giữ Small CT2 INT8 hiện tại. Chọn **padding 200 ms** cho đối chứng tiếp theo vì gain nhất quán trong ba nhóm con VietMed và ít chi phí hơn WSOLA/beam trên nhóm đó. Đăng ký trước phép đo trên audio nói tự nhiên mới, rồi mới replay hai phiên và đo mất partial/final. Chưa có bộ từ đích khóa độc lập cho hotwords, corpus LM phù hợp cho KenLM, cũng chưa chạy RNNoise, CTC verifier, ASR thứ hai, PhoBERT hay tuning gating. Không gán cho những phương án đó kết quả GPT-2/consensus; không đổi production và không fine-tune.

Tái lập trên `live/wrapper-matched-screen` với `PYTHONPATH=src:.`, CT2 artifact local, `PHOWHISPER_DEVICE=cpu` và `PHOWHISPER_COMPUTE_TYPE=int8`: `python -m benchmarks.live_wrapper_screen MANIFEST OUTPUT --artifact-sha256 DIGEST`. GPT-2: `python -m benchmarks.live_gpt2_wrapper MANIFEST OUTPUT --lm LOCAL_SNAPSHOT --artifact-sha256 DIGEST`; môi trường tích hợp dùng Transformers 4.57.6, tokenizers 0.22.2 và Hub 0.36.2. Có 66 test Python + 11 subtest đạt. Không push.

- Bảng theo nhóm và từng cấu hình: `/.shared/handoff/live-wrapper-screen/summary.csv`
- Kết quả CT2 theo bản ghi và số ứng viên: `/.shared/handoff/live-wrapper-screen/screen.json`
- Đối chứng GPT-2: `/.shared/handoff/live-wrapper-screen/gpt2.json`

## Đối chứng kết hợp WSOLA 0,9× + padding 200 ms

Cùng 14 bản ghi, 36 cửa sổ gốc, beam 1 mặc định và Small INT8. Chỉ xử lý audio **sau khi VAD đã cắt**: WSOLA rồi thêm đúng 200 ms silence mỗi biên. Chạy lại cùng lượt cả bốn nhánh; các timing của vòng trước không dùng làm đối chứng. p95 gộp theo 36 cửa sổ: mặc định 1,97 s, padding 1,91 s, WSOLA 2,08 s, kết hợp **2,23 s** (1/36 vượt 2,5 s). Ring buffer, mốc sample và partial không đổi.

| Cấu hình | VietMed WER/CER | FLEURS WER/CER | Clip được duyệt WER/CER | p95 final decode gộp |
|---|---:|---:|---:|---:|
| Mặc định | 11,86/7,29% | 25,17/12,36% | 12,37/6,43% | 1,97 s |
| Padding | 9,49/5,89% | 25,17/13,14% | 11,29/6,68% | 1,91 s |
| WSOLA | 11,07/6,26% | 25,17/12,67% | 10,75/5,93% | 2,08 s |
| Kết hợp | 10,28/7,10% | 20,98/10,66% | 15,05/8,20% | 2,23 s |

WebSocket smoke với hai phiên VietMed đồng thời: đều hoàn tất và đủ partial/final. WER mặc định → kết hợp **16,67→13,33%**, CER **8,46→9,62%**, p95 Stop→Completed **2,93→3,34 s** (hai lượt đo mỗi cấu hình). Không đánh đồng với 2,23 s decode hoặc độ trễ hiển thị Chrome. Kết hợp không thắng trên lời nói tự nhiên đã duyệt, nên giữ padding riêng làm ứng viên xác nhận, không áp dụng mô hình kết hợp mặc định. Có thể hiện nháp theo từ sau khi nhận được text; animation không được trì hoãn final, không được dùng thay đổi số đo thời điểm chữ hiện, và cần hỗ trợ reduced motion. Chưa thay UI/runtime mặc định.

- `/.shared/handoff/live-padding-wsola/summary.csv`
- `/.shared/handoff/live-padding-wsola/replay-base.json`
- `/.shared/handoff/live-padding-wsola/replay-combined.json`

## Ứng viên giữ lại: P200 (chưa phải mặc định)

**P200 = 200 ms PCM im lặng mỗi biên, chỉ sau khi Silero đã chốt cửa sổ final.** Giữ nguyên file gốc, biên sample/protocol, VAD, partial, Small CT2 CPU INT8, beam 1 và fallback. Hai lượt trên **cùng** 14 bản ghi tái hiện VietMed WER/CER **11,86/7,29% → 9,49/5,89%**; cả podcast, talkshow và điện thoại đều giảm WER. FLEURS WER giữ 25,17% nhưng CER tăng 12,36→13,14%; một clip xã hội WER giảm 12,37→11,29% nhưng CER tăng 6,43→6,68%. Lỗi gần biên VietMed không giảm (0→1 insertion), nên chưa chứng minh P200 sửa mất từ tại biên. Đây là ứng viên hồi quy tốt, **không** phải xác nhận trên một bộ ghi âm độc lập. WSOLA + P200 đã đo và không giữ trong vòng xác nhận chính (xem bảng trên).

| Thứ tự | Tổ hợp / cấu hình đối chứng | Lý do và điều kiện bác bỏ |
|---|---|---|
| 1 | **P200 + hotwords tùy phiên**, chỉ final. Lấy tên riêng/thuật ngữ do người nói cung cấp trước, không trích từ reference test. | Cơ chế bổ sung cho P200: gợi ý từ vựng không đổi waveform, không thêm model neural. [Faster-Whisper 1.2.1](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/transcribe.py) hỗ trợ `hotwords` dạng gợi ý, không phải ràng buộc bắt buộc và không tác dụng nếu có `prefix`. So base/P200/hotwords/cả hai; báo đúng tên, số vi phạm và chèn từ trên clip không nói từ gợi ý. Bỏ nếu lời nói chung kém hơn hoặc từ khóa tự xuất hiện. Không dùng final trước làm danh sách. |
| 2 | **P200 bất đối xứng: 200/0 và 0/200 ms** so với 0/0 và 200/200 | Đây là cắt bỏ một thành phần, không phải thêm model. Xem lợi ích cần biên nào, ghi WER/CER và insertion/deletion ở đầu/cuối. Không giả định pad một biên luôn nhanh hơn; đo. Ưu tiên làm cùng lúc với xác nhận P200 vì không cần dữ liệu hotwords. |
| 3 | **Thay một phần P200 đầu bằng ngữ cảnh audio thật đã có sẵn**, tối đa 100 ms trước biên (chỉ phần **chưa gửi vào đoạn trước**); phần thiếu vẫn dùng zero, 200 ms cuối giữ nguyên | Zero không khôi phục được âm đã mất. [Mã nguồn VAD Faster-Whisper](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/vad.py) có `speech_pad_ms` mở rộng khoảng mẫu trên waveform, khác đệm zero. So cấu hình có **cùng tổng độ dài đệm** để tách tín hiệu thật khỏi số mẫu. Không chờ audio tương lai, không thêm overlap ở vòng này, bỏ nếu lặp/mất từ tăng. Pre-roll 512 ms toàn cục đã thất bại; đây chỉ đáng thử trên tập có lỗi onset được đánh dấu trước. |
| Hoãn | **P200 + rerank top-3 chỉ đoạn khó** | Chỉ mở lại nếu đo top-3 trên **chính cửa sổ đã pad** cho thấy dư địa mới. Chạy beam top-1 trên cùng pool để tách gain của rerank. Không chạy GPT-2 thường trực: lượt trước gain chủ yếu từ một clip, talkshow giảm chất lượng; KenLM còn cần corpus phù hợp. |

**Gate của vòng sau:** khóa các mẫu nói tự nhiên mới, chọn theo bản ghi/người nói, giữ VietMed/FLEURS cũ làm hồi quy. Chạy P200 đối đầu mặc định trước; chỉ mở một tổ hợp nếu P200 không làm xấu nhóm chính. Báo WER/CER, số clip tốt/kém, lỗi tên/biên, và p95 tính cả bước tiền xử lý. Mốc **2,5 s** áp cho đồng hồ được chọn trước: p95 giải mã final để sàng lọc; nếu dùng làm ngân sách UI thì đo riêng speech-end→visible-final với mốc độc lập và tải 1/2 phiên. Stop→Completed là đồng hồ khác; animation theo từ không thay được số đo. Các cấu hình trong bảng **chưa được chạy**.

## Kiểm chứng padding một biên và hướng không cần dữ liệu production

Đối chứng `0/0`, `200/200`, `200/0`, `0/200` ms (đầu/cuối). Áp vào đúng cửa sổ **final** sau VAD, giữ beam/fallback và checkpoint; xoay thứ tự biến thể theo cửa sổ. Dùng 9 VietMed và 1 clip được duyệt đã đo, thêm 4 FLEURS Test chưa dùng ở các manifest Live đối chiếu (không tuyên bố chưa từng được dùng trong mọi benchmark lịch sử). Không thêm voice/hotwords production. Giữ riêng nhóm để tránh một clip dài chi phối.

Các hướng tiếp theo có thể thử trước khi phát hành:

1. **Cùng tổng thời lượng:** thêm `100/100` vào phép so `200/0` và `0/200`. Ba cấu hình đều thêm 200 ms, nên tách được yếu tố vị trí khỏi tổng số mẫu. Đây là phép thử tiếp theo ưu tiên thay vì grid nhiều mức.
2. **Chỉ pad đoạn final ngắn:** chọn ngưỡng cố định trước khi xem score, chẳng hạn ≤5 s, rồi so với luôn pad. Báo theo nhóm độ dài và tỷ lệ kích hoạt, kiểm tra xem việc bỏ pad trên đoạn dài có bỏ mất gain hay không. Không chọn ngưỡng từ chính nhóm kiểm chứng. Nếu có đủ mẫu, tính cả độ trễ và lỗi WS theo tải hai phiên.
3. **Lọc ù trầm trên đoạn nhiễu đã xác định:** chỉ làm đối chứng offline với [FFmpeg `highpass`](https://ffmpeg.org/ffmpeg-filters.html#highpass) (ví dụ 70 Hz) trước padding. Dùng audio công khai/đã duyệt và bản thêm nhiễu tần số thấp cố định như phép thử stress, giữ cả bản sạch. Đây không phải thuốc cho mọi loại nhiễu, có thể ảnh hưởng giọng trầm; không đổi Chrome hay VAD cùng lúc.

Để sau phát hành: hotwords theo phiên và lấy thêm âm thật trước điểm cắt. Việc hoãn không ngụ ý tự động thu audio người dùng sau khi phát hành; cần quy trình đồng ý và quyền sử dụng riêng. Không coi 2,5 s giải mã final là ngưỡng thực tế trên UI; đo `Stop→Completed` và `speech-end→visible-final` bằng các đồng hồ riêng.

### Kết quả đo padding đầu/cuối (42 cửa sổ, 14 bản ghi)

| Đầu/cuối | VietMed WER/CER | FLEURS mới cho vòng Live WER/CER | Clip được duyệt WER/CER | CT2 final p95 gộp |
|---|---:|---:|---:|---:|
| 0/0 | 11,86/7,29% | 19,27/9,19% | 12,37/6,43% | 2,09 s |
| 200/200 | 9,49/5,89% | 22,92/10,91% | 11,29/6,68% | 1,78 s |
| 200/0 | 10,28/6,36% | 23,44/11,52% | 11,29/6,81% | 1,73 s |
| 0/200 | 11,46/7,20% | 20,83/10,05% | 11,83/6,31% | 1,71 s |

9 VietMed lặp lại lợi ích của P200; đầu-only giữ được một phần nhưng không hơn cả hai biên. Cả ba cách pad đều giảm chất lượng trên 4 FLEURS khác ở vòng này. Tất cả cấu hình có 0/42 cửa sổ vượt 2,5 s trong lượt đo cô lập; không suy ra tốc độ ổn định hơn từ một lượt. WebSocket 2 phiên trên cùng cặp VietMed: 200/200 WER 11,67%, Stop→Completed p95 3,00 s; 200/0 15,00% và 2,53 s; 0/200 13,33% và 3,07 s. Tất cả hoàn tất, không thiếu partial/final; không có đối chứng 0/0 mới trong lượt WebSocket này và chỉ hai quan sát mỗi cấu hình. Không so các số này với speech-end→visible-final. Giữ 0/0 mặc định và P200 là ứng viên thử nghiệm, ưu tiên 100/100 tiếp theo để so cùng tổng 200 ms. Không mở hotwords/ngữ cảnh âm thật trước phát hành theo phạm vi đã chốt.

- Bảng điểm: `/.shared/handoff/live-padding-sides/summary.csv`
- Cổng độ trễ 2,5 s: `/.shared/handoff/live-padding-sides/timing.csv`
- Báo cáo WebSocket: `/.shared/handoff/live-padding-sides/replay-both.json`, `/.shared/handoff/live-padding-sides/replay-left.json`, `/.shared/handoff/live-padding-sides/replay-right.json`

## Thử tổng padding 200 ms, chỉ pad đoạn ngắn và lọc ù

Cùng 14 bản ghi và 42 cửa sổ từ vòng trái/phải. So trên cùng lần chạy; chọn ngưỡng **≤5 s** trước khi đo. Gate không chạy lại CT2: từng điểm/timing lấy từ đúng lượt `0/0` hoặc `200/200` tương ứng (sàng lọc offline policy, chưa đo queue). Không đổi VAD, partial hay mặc định.

| Phương án | VietMed WER/CER | FLEURS WER/CER | Clip được duyệt WER/CER | p95 xử lý final gộp |
|---|---:|---:|---:|---:|
| 0/0 mặc định | 11,86/7,29% | 19,27/9,19% | 12,37/6,43% | 2,06 s |
| 200/200 luôn | 9,49/5,89% | 22,92/10,91% | 11,29/6,68% | 1,99 s |
| 200/0 | 10,28/6,36% | 23,44/11,52% | 11,29/6,81% | 2,27 s |
| 0/200 | 11,46/7,20% | 20,83/10,05% | 11,83/6,31% | 2,06 s |
| 100/100 | 9,49/5,23% | 21,35/10,29% | 10,75/6,31% | 2,02 s |
| 200/200 chỉ ≤5 s | 11,46/7,20% | 21,35/10,29% | 11,29/6,18% | 2,03 s |

100/100 là ứng viên ưu tiên kế tiếp: cùng WER VietMed với 200/200 nhưng CER thấp hơn, giữ mức tăng lỗi FLEURS nhỏ hơn (vẫn kém mặc định), và có WER thấp nhất trên clip duyệt. Gate 5 s bật ở 22/42 đoạn nhưng chỉ 3/12 ở VietMed, làm mất phần lớn lợi ích VietMed của 200/200. Không chỉnh ngưỡng tiếp trên chính bộ này. Tất cả sáu nhánh có 0/42 cửa sổ vượt 2,5 s trong lượt so padding; không suy ra cùng latency khi chạy Live.

| So P200 sạch/ù, 5 bản ghi (18 cửa sổ) | WER/CER | p95 gồm tiền xử lý |
|---|---:|---:|
| Audio gốc + P200 | 10,53/5,90% | 1,79 s |
| Audio gốc + high-pass 70 Hz + P200 | 11,40/7,00% | 2,59 s |
| Thêm ù 50 Hz ở 12 dB SNR + P200 | 10,53/5,97% | 1,98 s |
| Cùng tiếng ù + high-pass 70 Hz + P200 | 11,11/6,59% | 2,17 s |

Không giữ high-pass: mô phỏng ù dùng cùng reference, tiêm nhiễu sau VAD để giữ biên, không thể hiện microphone/echo thật. Nhiễu này hầu như không ảnh hưởng WER, và lọc còn làm xấu cả sạch lẫn nhiễu. Số sạch dùng audio chưa thêm ù chứ không nhất thiết là phòng thu không nhiễu. Chỉ kiểm latency final offline, không đo Chrome/WebSocket hai phiên cho các biến thể mới.

Tái lập trên `live/padding-budget-and-hum`: `PYTHONPATH=src:. python -m benchmarks.live_padding_budget_ab MANIFEST OUTPUT --artifact-sha256 DIGEST` với CT2 Small CPU INT8 và FFmpeg. 70 test Python + 11 subtest đạt. Giữ mặc định 0/0; xác nhận 100/100 so với 0/0 và P200 trên audio nói tự nhiên độc lập trước khi triển khai. Bảng CSV: `/.shared/handoff/live-padding-budget/summary.csv`; dữ liệu đo chi tiết: `/.shared/handoff/live-padding-budget/results.json`.
