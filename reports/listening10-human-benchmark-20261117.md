# Benchmark 10 transcript người dùng sửa — 2026-11-17

## Phạm vi và kết luận

Đã thử đúng ba workflow trên đủ 10 audio tại
`data/benchmark/vi-speech-ytb-listening-10`, tổng **3.562,64 giây
(59 phút 22,64 giây)**, **14.939 whitespace tokens reference**.
Transcript là bản người dùng cung cấp sau khi nghe/sửa, chưa có người nghe độc
lập thứ hai kiểm duyệt. Không dùng transcript làm prompt hoặc train/tuning.
`01`/`02` không đổi so với snapshot đã benchmark trước; `03`–`10` thay đổi so
với manifest chuẩn bị. Không ghi đè audio, transcript hoặc manifest nguồn.

- Native và CT2 public-style: **10/10 thành công**.
- CT2 VAD/chunked: **8/10 thành công**, lỗi `ValueError: Invalid backend timestamp`
  tại `03` (row1344), `07` (row70106). Không có transcript hoàn chỉnh cho hai
  file này, WER/CER để thiếu chứ không gán bằng0 hoặc giả định100%.
- CT2 public-style là ứng viên sử dụng thực dụng nhất hiện tại: chạy đủ file,
  gần chất lượng native và nhanh hơn trong lượt đo này.
- VAD/chunked giảm deletion trên subset chạy được, nhưng có regression rõ ở
  file08 và lỗi vận hành; **chưa phù hợp thay default**.

Đây là ba workflow của **cùng PhoWhisper-small**, không phải ba bộ weights độc
lập. Native checkpoint/CT2 cùng nguồn official đã ghi ở báo cáo VietMed100;
revision `a86b604c346caf7148c37512eafe783a16420adb`.

## Protocol

Dùng lại `benchmarks.listening_pair`, snapshot transcript hiện tại, SHA-256
reference/audio/model/source trước-sau. PyAV giải mã cùng WAV mono24kHz thành
mono float32 16kHz; hash waveform của cả ba worker giống nhau.

- Native: public API hiện tại, timestamp-off, temperature fallback, no VAD.
- CT2 public-style: beam1/temp0, best_of5 khi fallback, temperature
  `[0,.2,.4,.6,.8,1]`, timestamp-off, no VAD.
- CT2 VAD/chunked: Silero, tối đa25s, padding0,2s, timestamp-on, beam1/temp0.
- Tất cả: CUDA FP16, batch1, seed42,4CPU threads, context/GPT-2 off.
- Mỗi workflow1lượt để tiết kiệm thời gian; chạy process riêng, tuần tự.
  Không suy ra độ ổn định, CI chất lượng hoặc SLA từ lượt đo này.

Timing đồng bộ CUDA, gồm file decode/resample+API call; không gồm scoring/hash
hoặc warmup. Native/CT2 public preload loại khỏi timing. Long-form hiện tạo lại
CT2 model mỗi API call, nên thời gian load đó **được tính**. Không so runtime
trực tiếp với báo cáo ngày trước: máy lần này chậm đáng kể, chưa xác định nguyên
nhân. Thứ tự cố định/tải nền/nhiệt/clock đều có thể ảnh hưởng.

WER=(S+D+I)/reference tokens; tiếng Việt tách whitespace, gần đơn vị âm tiết,
không phải từ đã word-segment. CER theo ký tự, gồm spaces. Normalize NFC/casefold,
dấu câu thành spaces, collapse whitespace; giữ dấu và chữ số, không ánh xạ tên
thương hiệu, số hay mã sản phẩm. Corpus score gộp edit totals, không trung bình
phần trăm từng file. WER không phải tỷ lệ sai ý nghĩa.

## Kết quả toàn bộ file chạy thành công

| Workflow | Thành công | WER% | CER% | Word S/D/I | Inference s | RTF |
|---|---:|---:|---:|---|---:|---:|
| Native |10/10|18,8299|13,0037|1366/1068/379|1544,2884|0,43347|
| CT2 public-style |10/10|18,4818|12,9815|1353/1005/403|521,7000|0,14644|
| CT2 VAD/chunked |8/10|15,8040*|10,3264*|1014/553/320|488,1412*|0,16865*|

**Dấu *: chỉ8file, không được so trực tiếp với hàng10file.**
VAD mất thêm72,9835s cho hai lần inference thất bại; tổng thời gian API đo cho
10attempts là561,1248s, không phải thời gian tạo đủ10transcript.

CT2 public nhanh2,96× native theo tổng giây lượt này. WER thấp hơn0,3481điểm
phần trăm, CER gần bằng; không tuyên bố cải thiện có ý nghĩa thống kê.

### So sánh công bằng trên cùng8file

Subset: `01,02,04,05,06,08,09,10`, tổng2894,4s.

| Workflow | WER% | CER% | Word S/D/I | Inference s |
|---|---:|---:|---|---:|
| Native |17,4874|12,1678|1002/784/302|1240,0685|
| CT2 public-style |17,1776|12,1618|994/732/325|419,4887|
| CT2 VAD/chunked |15,8040|10,3264|1014/553/320|488,1412|

VAD so CT2 public giảm179deletions, tăng20substitutions, giảm5insertions;
WER giảm1,3735điểm phần trăm. Thắng6/8file, thua01và08. Missing samples có thể
không ngẫu nhiên: đặc biệt07là một file khó, nên không suy rộng subset thành
kết quả cả10file. VAD/chunking/timestamp/fallback cùng đổi, không quy gain cho
VAD riêng lẻ.

## Xếp hạng theo file

| File / chủ đề dự kiến | Native WER% | CT2 public WER% | VAD WER% |
|---|---:|---:|---:|
|01 – hội thoại hỗ trợ người neo đơn|20,11|19,71|22,19|
|02 – tư vấn máy tính|13,32|12,64|8,52|
|03 – bóng đá|16,88|16,34|Lỗi timestamp|
|04 – trải nghiệm TV|18,12|17,62|12,41|
|05 – công nghệ/bất động sản|17,75|17,02|8,51|
|06 – cửa hàng phụ kiện|14,76|14,55|13,22|
|07 – vật liệu/nội thất|31,47|31,00|Lỗi timestamp|
|08 – kinh tế/đầu tư|13,31|14,09|18,66|
|09 – trải nghiệm cá nhân|8,31|8,31|7,60|
|10 – hội thoại/tiểu phẩm|33,38|32,23|31,84|

Chủ đề theo metadata, chưa xác nhận độc lập bằng nghe. File07và10chiếm20,53%
reference tokens nhưng **35,13% tổng word edits của CT2 public**. Đây là ưu tiên
review/phát triển; không để điểm trung bình che hai trường hợp khó này.

## Các vùng sai lệch lớn nhất

Toàn bộ edit blocks có ở `errors-ranked.csv`, xếp theo số edit token liên tiếp,
không theo phần trăm WER của đoạn cực ngắn. Đây là alignment so với reference,
không tự động chứng minh nguyên nhân âm học. Vị trí `[a,b)` là token index0-based
trong reference đã normalize, **không phải giây**. Không có gold word timestamps.

| File/workflow | Vị trí | Loại/số token | Reference hoặc vấn đề |
|---|---|---|---|
|08/VAD|[261,323)|Bỏ62|`và chính các nạn nhân chúng ta không biết được ... nếu elon musk bỏ ra một phẩy năm tỷ đô la`|
|10/VAD|[857,906)|Bỏ49|`đó ơi bạn gì á ơi đứng lại đi mà ... tại cậu là người xấu ...`|
|04/Native|[787,815)|Bỏ28|`đi cái phần ánh sáng xanh khá là tương đối và sẽ giúp bảo vệ mắt ...`|
|04/CT2 public|[787,814)|Bỏ27|Gần cùng cụm phía trên|
|08/CT2 public|token1102|Thêm25|`trong cái năng lượng và các thời thiếu mà các lĩnh vực đó là những cái mà các lĩnh vực này phải thông thường tăng`|
|02/Native|[376,396)|Bỏ20|`năm mươi phần trăm máy cũ nhập từ trung quốc về việt nam đã bị thương lái thay thế linh`|
|05/CT2 public|[1485,1504)|Bỏ19|`truyền thống tối thiểu những cạnh tranh không lành mạnh và tối ưu hóa lợi nhuận cho các bên`|
|10/CT2 public|[417,436)|Bỏ19|`rồi á tôi thích chơi với con gái được ông không thèm chơi với ông nữa rồi đi vô`|
|07/CT2 public|[1022,1029)|Thay7|`trời ch trọt nè nó nói là` → `từng cái trò từng cái ném nó`|

File08/VAD còn mất16tokens tại[324,340), tiếp tục nội dung số tiền mua bitcoin.
Không coi đó là đoạn silence chỉ vì pipeline không xuất text; phải nghe/audit
VAD coverage để biết bị bỏ ở VAD hay decoder.

### Tên riêng và quy ước viết

Các tên/mã như `thinkpad`, `proptech`, `mgi`, `kdc`, `fpt`, `pc1` dễ bị phiên âm
thành nhiều token. Ví dụ08/CT2 public: `kdc fpt pc1 chẳng hạn` →
`chín pi su on giả`, kèm insertion phía trước `ka đê xê ét chín`.
File05/VAD có các insertion kiểu `pơ giờ o bê tê e xê hát bởi do pờ ti tếch`.
Một phần có thể là khác quy ước chép acronym/phát âm; phải nghe trước khi coi
mọi insertion là lời bịa. Không tự harmonize sau khi xem kết quả để làm đẹp score.

### Timestamp và độ tin cậy vận hành

Ngoài03/07bị chặn bởi validator, **118/200segments** trên8file có ít nhất5tokens
trong span<0,2s. Đây là structural warning, **không phải timestamp error rate**
đo bằng human alignment. Chưa dùng làm phụ đề production. Không clamp/sửa timestamp
để che lỗi. Chưa xác định invalid timestamp là chồng lấn, vượt biên hay dạng nào;
cần lưu raw chunk/backend output trong một lượt debug riêng trước khi sửa.

## Đề xuất cải tiến, theo thứ tự

1. **Ổn định long-form trước khi đổi weights.** Thêm regression fixture cho
   invalid backend timestamp; lưu chunk boundary và raw timestamp để xác định
   nguyên nhân. Nếu sản phẩm cần text-only, có thể thiết kế fallback giữ text với
   khoảng chunk và gắn `alignment_unverified`, nhưng phải kiểm tra đủ nội dung,
   ghi rõ fallback, không giả timestamp chính xác. Benchmark hiện tại không làm vậy.
2. **Thử chunking với decode public-style.** Giữ nguyên vùng VAD/chunk, source
   weights và FP16; đổi timestamp-off+temperature fallback. So sánh deletion và
   substitution riêng, đặc biệt01/08/10. Đây là ablation gói decode; nếu có lợi,
   tách timestamp và fallback thành thử nghiệm riêng. Không chạy thêm trong đợt này.
3. **Ưu tiên file07/10 và cụm mất dài ở08.** Nghe đầu/cuối chunk, lời đáp nhỏ,
   tiếng chồng lấn/nhạc nếu có; xác minh thay vì suy từ tên chủ đề. VAD false
   negative không sửa được bằng GPT-2. Nếu hard cut là nguyên nhân, thử biên cắt
   tại khoảng nghỉ trước khi thêm overlap/dedup phức tạp.
4. **Chuẩn hóa quy ước tên/số trước benchmark mới.** Giữ main score hiện tại;
   định nghĩa trước một bảng alias hợp lệ và báo thêm secondary score/entity
   accuracy nếu cần. Glossary prompt chỉ từ metadata/từ điển có sẵn độc lập với
   test reference; chưa bật previous-context hoặc GPT-2 mặc định.
5. **Fine-tune sau khi đã tách lỗi pipeline.** Thu thêm dữ liệu hội thoại/khẩu ngữ,
   vùng miền và domain còn yếu, chép đúng audio thay vì viết lại cho trôi chảy.
   Chia train/dev/test theo recording/video/người nói khi xác minh được provenance,
   không chia ngẫu nhiên các chunk cùng video. Giữ10file này làm diagnostic/dev
   nếu dùng để chọn tham số; không train trên chúng rồi báo lại là test độc lập.
   Chỉ đánh giá cuối trên tập mới chưa dùng chọn cấu hình. Nếu fine-tune small,
   dùng training/local hiện có, không thêm framework mới.

**Quyết định thực dụng:** giữ Native làm đối chứng, ưu tiên CT2 public-style cho
text-only local; chưa promote VAD/chunked. Chưa đổi production default, model
weights, context hay GPT-2.

## Artifacts, sự cố và tái lập

Private artifacts (gitignored):
`outputs/benchmarks/listening10-human-20261117/`:

- `inputs.json`, `references/`: snapshot bytes và checksum reference hiện tại.
- Mỗi workflow: report, text và JSON từng file; VAD thêm hai failure JSON.
- `files.csv`: WER/CER/S-D-I/thời gian/RTF từng file chạy được.
- `errors-ranked.csv`: mọi edit block, reference/hypothesis/context và token index.
- `comparison.json`: metrics pooled, matched8subset, failure và timestamp warnings.
- Thư mục/log có hậu tố `timeout-partial`, `failed-first`: các lần chưa hoàn tất,
  **không trộn** vào kết quả chính.

Lần gọi shell đầu timeout1800s: Native đã xong, CT2 public mới xong4file; CT2
public được chạy lại đủ10file trong process mới. Lần VAD đầu dừng tại03; thêm
`--keep-going` vào runner để ghi lỗi và chạy các file còn lại, rồi chạy lại đủ10
attempts. Không thay inference/validator. Runner hash khác giữa hai workflow
đầu và VAD vì thay error handling này; report từng worker giữ source hash thực.

Audit bằng `benchmarks.analyze_listening` recompute mọi score của28predictions,
kiểm tra identity, snapshot/source reference/audio/model/inference hashes,
paired waveform và matched subset. Runner cũ không còn nguyên bytes nên audit
không khẳng định current runner hash trùng hai lượt đầu; các inference source
và model vẫn khớp cả ba. Không dùng HEAD một mình làm provenance (dirty=true).

Môi trường: RTX3050Laptop4GB, Python3.14.8, Torch2.14.1, Whisper20250625,
faster-whisper1.2.1, CT2 4.9.0, PyAV16.1.0, ONNX Runtime1.32.0, jiwer4.0.0,
NumPy2.5.3. Overlay venv dùng chung stack, không fully isolated.

```sh
export PYTHONPATH=.:src
export LD_LIBRARY_PATH="$PWD/.venv-ct2-benchmark/lib/python3.14/site-packages/nvidia/cublas/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cudnn/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cu13/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
RUN=outputs/benchmarks/listening10-human-rerun
.venv-ct2-benchmark/bin/python -m benchmarks.listening_pair --prepare \
  --data data/benchmark/vi-speech-ytb-listening-10 --output "$RUN"
# Run individually so a shell timeout does not interrupt a later workflow.
for mode in native-public ct2-public ct2-longform; do
  .venv-ct2-benchmark/bin/python -m benchmarks.listening_pair \
    --mode "$mode" --repeats 1 --keep-going --output "$RUN"
done
.venv-ct2-benchmark/bin/python -m benchmarks.analyze_listening "$RUN"
```

Output phải mới. Không tải model/dataset. Không chạy thêm cấu hình thứ tư.

Verification: audit28predictions đạt; listening-pair smoke3/3 đạt (0,022s),
compileall hai benchmark modules và `git diff --check` đạt. Không chạy toàn bộ
regression suite. Smoke không được dùng thay bằng chứng chất lượng ASR.
