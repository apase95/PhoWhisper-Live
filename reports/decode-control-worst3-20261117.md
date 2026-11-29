# Bộ điều khiển giải mã CT2 trên3sample khó — 2026-11-17

## Kết luận

Đã triển khai policy retry CT2 nhỏ, không thêm weights/train/model khác, và chạy
baseline+controller trên01/07/10. **Không có cải thiện chất lượng trong thử nghiệm
này:** WER gộp27,2454%→27,2685%, CER17,5021%→17,5192%, thời gian+7,65%.

Controller giữ **tắt mặc định**. Cả6file-level inference thành công;20chunk retries
không lỗi runtime, nhưng candidate được chọn duy nhất làm reference WER xấu hơn.
Không chỉnh policy sau khi thấy kết quả để tạo gain hậu nghiệm.

## Vì sao chọn01,07,10?

Dùng bảng **CT2 public-style đủ10file** đã có, không trộn WER nhiều cấu hình để
xếp hạng:10=32,2272%,07=31,0000%,01=19,7127% là top3cao nhất. Nguồn:
`outputs/benchmarks/listening10-human-20261117/ct2-public/report.json`.

Đây là tiêu chí chọn mẫu lịch sử; benchmark mới bên dưới dùng **cùng CT2
VAD/chunked** cho cảhaiđiều kiện, không so trực tiếp điểm mới với public-style cũ.
Không gọi ba file này là top3đã được xác nhận lại trên toàn bộ10file với VAD mới.
Lựa chọn/policy lưu trước inference trong`policy-before-inference.json`.

Tổng1048,96s audio (17phút28,96s),4320reference whitespace tokens. Reference là
bản người dùng sửa, chưa independent human audit. Đây là tập dev đã biết lỗi,
không phải held-out validation hay bằng chứng tổng quát hóa.

## Thiết kế đã chốt trước khi chạy

`LongFormConfig(decode_control=True)` hoặc CLI`--decode-control` ở long-form.
Không đổi weights, VAD/chunk/padding/timestamp, không GPT-2/native/hotwords hoặc
chuẩn hóa spelling. Gradio/public short-clip pipeline không tự bật tính năng này.

### Lượt1

PhoWhisper-small CT2 beam1, best_of5 khi fallback `[0,.2,.4,.6,.8,1]`, Vietnamese,
FP16 CUDA, context off, timestamp-off. Hoàn thành **toàn bộ first-pass chunks**
trước khi retry, giữ nguyên text/score/segments gốc.

### Gate và budget

Policy version`ct2-selective-v1`:

- Các quality flags hiện có: empty, low_logprob<-1, repetition/compression,
  word_rate>6whitespace tokens/s, VAD/no-speech conflict.
- Bổ sung`uncertain`khi avg_logprob<-0,35;`short_chunk`khi chunk<=2s.
- Ưu tiên existing quality flags, tiếp theo số tín hiệu, tiếp theo score thấp nhất;
  tie giữ thứ tự thời gian. Không dùng reference để gate/rank.
- Budget maxfloor(25%chunks), tối thiểu1cho recording không rỗng; không phải
  budget theo số giây. Trên ba file:budget6/15/7, thực tếretry1/15/4.

### Lượt2 và selector

Retry đúng waveform interval bằng cùng cached CT2 model, beam5, temperature0,
không sampling fallback, không prompt/context mới. Không padding rộng thêm để
tránh text trùng từ audio hàng xóm khi chưa có alignment.

- Candidate rỗng/abnormal/invalid timestamps hoặc lỗi inference: giữ bản gốc.
- Text không đổi sau casefold/whitespace comparison: giữ bản gốc,`unchanged`.
  Đây chỉ là so sánh, không áp chuẩn hóa lên text output.
- Với original không rỗng: chặn đổi chuỗi chữ số, chặn token-count ratio ngoài
  0,75–1,25. Chữ số viết bằng lời **không được bảo vệ** bởi digit guard.
- Require score sẵn có và không thấp hơn bản gốc; chọn khi quality flags được
  xóa hoặc score tăng>=0,08. Avg_logprob là decoder score có điều kiện audio và
  text prior, không phải bộ kiểm chứng âm học độc lập hay p(transcript đúng).
- Original rỗng: candidate không rỗng và không quality flags có thể được chọn
  theo nhánh recovery riêng, vẫn chưa được chứng minh đúng audio.
- Mọi lần chọn là`selected_unverified`, không gọi là corrected/verified.

Policy là heuristic reference-free, **không phải neural layer đã học**. Bộ chọn
có thể chọn sai dù score tăng và cấu trúc trông hợp lệ.

## Protocol kiểm soát

- Official PhoWhisper-small revision`a86b604c346caf7148c37512eafe783a16420adb`,
  cùng local CT2 artifact, không tải mới model/dataset.
- RTX3050Laptop4GB, CUDA FP16, batch1,4CPU threads, seed42.
- Baseline và controlled chạy worker riêng tuần tự,1lượt mỗi file/điều kiện.
- **Reset seed42trước mỗi recording** ở cảhaiworker, ngoài timed section. Ngăn
  retry trong file trước ảnh hưởng RNG của first-pass file sau.
- Audit xác nhận first-pass text **giống hệt** giữa haiđiều kiện trên từng file.
  Cùng reference/audio/waveform/model/source hashes, cùng VAD và chunk boundaries.
-01=25chunks,07=60chunks,10=28chunks:113first-pass chunks mỗi condition,
  controlled thêm20decodes; số này không gồm warmup.
- Timing đồng bộ CUDA, gồm file decode/resample+API/controller, loại preload,
  warmup, seed setup, scoring/serialization/hash. Fixed-order/thermal/tải nền
  có thể ảnh hưởng timing. Một lượt không tạo SLA hoặc CI chất lượng.

WER/CER theo scorer cũ: NFC/casefold/punctuation-to-space/collapse whitespace,
giữ dấu/số, CER gồm spaces. Corpus tỷ lệ từ edit totals, không trung bình tỷ lệ
mỗi file. Reference không được viết lại theo output.

## Kết quả

| File | Baseline WER% | Controller WER% | Baseline CER% | Controller CER% | Baseline s | Controller s |
|---|---:|---:|---:|---:|---:|---:|
|01|21,7079|21,7079|15,2299|15,2299|49,5104|50,1157|
|07|29,8000|29,8000|18,4992|18,4992|73,8665|85,0601|
|10|29,2278|29,2916|18,3276|18,3743|61,5143|63,8515|
|**Gộp**|**27,2454**|27,2685|**17,5021**|17,5192|**184,8912**|199,0274|

| Điều kiện | Word S/D/I | Word edits | Character S/D/I | RTF |
|---|---|---:|---|---:|
|Baseline|813/222/142|1177|1336/972/768|0,17626|
|Controller|811/223/144|1178|1338/970/771|0,18974|

Chênh lệch: **+1word edit/+3character edits**, WER+0,0231điểm phần trăm,
CER+0,0171điểm. Thời gian thêm14,1361s/**7,65%**. Không tuyên bố statistical
significance hay equivalence từ khác biệt nhỏ trên3file.

## Controller thực sự làm gì?

| File | Gate | Retry | Text không đổi | Bị từ chối | Được chọn | Bỏ qua vì budget |
|---|---:|---:|---:|---:|---:|---:|
|01|1|1|1|0|0|0|
|07|16|15|10|5|0|1|
|10|4|4|3|0|1|0|
|**Tổng**|21|20|14|5|1|1|

18short_chunk signals,3word_rate,1uncertain; một chunk có nhiều signal nên tổng
signal không bằng số chunk. Không có failed retry.20/113chunks=17,70%được retry.

Phần lớn retry07trên đoạn ngắn cho đúng cùng text; tăng beam không bổ sung âm
thanh/ngữ cảnh mới. Nhiều lỗi của07không có score thấp nên gate khó nhận ra.

### Lần chọn duy nhất, sample10

Chunk8(1-based), interval **104,056–107,112s** (01:44.056–01:47.112):

- Trước:`ô ô nho bộ nho bộ nho bộng lạnh ấy.`
- Sau:`ô ô dạ buồn dạ buồn dạ buồn lấy đây đây.`
- Avg_logprob:-0,35808→-0,18190, vượt margin0,08.
- Gate:`uncertain`; selector:`score_margin_with_guards_unverified`.

Bản sau vẫn có vòng lặp ngắn và làm full-recording reference WER xấu hơn1edit.
Không có gold word timestamps để chấm local WER hoặc khẳng định đây là câu gold
nào tại đúng mốc từ. Các mốc trên chỉ là enclosing chunk interval.

Đây là counterexample rõ: score tăng không chứng minh nội dung đúng. Repetition
heuristic cũ dựa compression/unique-word ratio chưa bắt được mọi lặpngắn, nhưng
cấm mọi câu lặp cũng có thể phá hội thoại hợp lệ. Không thêm rule hậu nghiệm để
che lần chọn sai này hoặc báo lại kết quả đã tune như test mới.

## Quyết định

- **Không bật controller mặc định hoặc đổi baseline production.** V1không đáng
  dùng để giảmWER trên bằng chứng hiện tại.
- Giữ CT2 beam1, VAD/chunk/timestamp hiện tại và không hậu xử lý.
- Nếu tiếp tục nghiên cứu trong cùng model, cần đánh giá gate/selector/candidate
  coverage tách riêng; không chỉ tối ưu logprob. Phải tính cả false selections và
  chi phí của retry, không chỉ số đoạn được gọi là"đã sửa".
- Khả năng hiển thị vùng bất đồng/nghe lại có thể hữu ích cho review, nhưng chưa
  triển khai UI mới trong task này. Không hứa heuristic khác sẽ giảm lỗi nếu chưa đo.

## Code, artifacts và tái lập

Thay đổi: `src/phowhisper/longform.py` (policy/guard/two-pass controller),
`longform_cli.py` (opt-in flag), `benchmarks/listening_pair.py` (flag, per-file
seed, first-pass score/trace metadata), `analyze_listening.py` (first-pass audit).
Không thay weights hay các file data nguồn. API từ chối controller+context,
controller+beam!=1 và controller+native retry.

Private artifacts:
`outputs/benchmarks/decode-control-worst3-20261117/`:

- `baseline/`, `controlled/`: source/input fingerprints, frozen references,
  report và per-file text/JSON. JSON có`first_pass_text`, policy và từng chunk
  `control`(reasons,original/candidate segments/scores,decision reason).
- `comparison.csv/json`: pooled/per-file scores, statuses và chi phí.
- **`retry-audit.csv`**:21gated chunks, thời gian, before/after, score, decision.
- `compare.py`: recompute metrics, kiểm tra paired inputs/first-pass/VAD/chunks,
  budget và replay selector **không dùng gold làm tham số**.
- `policy-before-inference.json`, source snapshots, smoke logs.

```sh
export PYTHONPATH=.:src
export LD_LIBRARY_PATH="$PWD/.venv-ct2-benchmark/lib/python3.14/site-packages/nvidia/cublas/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cudnn/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cu13/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
RUN=outputs/benchmarks/control-new-run
.venv-ct2-benchmark/bin/python -m benchmarks.listening_pair --prepare \
  --samples 01 07 10 --data data/benchmark/vi-speech-ytb-listening-10 --output "$RUN"
.venv-ct2-benchmark/bin/python -m benchmarks.listening_pair \
  --mode ct2-longform --decode-control --repeats 1 --output "$RUN"
.venv-ct2-benchmark/bin/python -m benchmarks.analyze_listening "$RUN" \
  --modes ct2-longform
# Baseline: omit --decode-control, use a separate NEW output directory.
```

Runtime Python3.14.8, Torch2.14.1, faster-whisper1.2.1, CT2 4.9.0, PyAV16.1.0,
ONNX Runtime1.32.0, jiwer4.0.0, NumPy2.5.3. Venv overlay không fully isolated;
HEADdirty/hash được lưu trong reports. Không đo CPU INT8, cold/concurrent service,
word alignment hoặc chạy toàn bộ10recordings trong task này.

Verification: RED smoke trước code lỗi thiếu decode_control; GREEN6/6đạt trong
0,009s. Named selection11files:62tests/13subtests đạt trong4,01s;2warning
Gradio6/theme của overlay (web extra pin5.49.1), không full regression suite.
Ruff0.14.5 format-check5files, compileall, CLI help và diff whitespace đạt.
Paired audit đạt, replay selectors/budgets và recompute first/final scores.
Audio/reference SHA của ba file cũng khớp bảng full10đã dùng để chọn mẫu.
