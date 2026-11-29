# Hai recording social với transcript người dùng sửa — 2026-11-16

## Đúng reference vừa sửa, không phải nhãn ASR tải về

Người dùng đã nghe và sửa trực tiếp hai file `.txt` cũ. Benchmark đọc **nội dung
hiện tại**, không tải lại transcript và không ép khớp checksum transcript cũ.
Giữ nguyên manifest tải về làm provenance lịch sử; tạo manifest/snapshot mới
trong `outputs/benchmarks/social2-human-20261116/`.

| Row | Audio s | Reference tokens | Reference chars, gồm spaces | SHA256 reference hiện tại |
|---|---:|---:|---:|---|
| 2665 | 332,00 | 1.253 | 5.023 | `7e294fa3f54c2bb7dcc4554359a40f17cceef9f53c6669048b99264cf8a6a6ed` |
| 4382 | 341,28 | 1.479 | 6.430 | `fbc6e4f616fb93b34f157cdb262e3e340b0bee72e70246aebe0fa4683407570c` |
| Tổng | **673,28 (11p13,28s)** | **2.732** | **11.453** | |

Cả hai SHA reference khác bản tải ban đầu; hai WAV vẫn khớp SHA tải về. Snapshot
copy nguyên bytes, không sửa thêm nội dung. Trạng thái nhãn là **user-supplied
human-corrected**, chưa có người nghe độc lập thứ hai của dự án kiểm duyệt. Các
lỗi dưới đây là sai lệch so với reference này; không dùng mô hình để viết lại gold.

## Chạy thực và protocol

**3 workflow × 2 recording × 3 lượt = 18 lượt inference**, không lỗi. Transcript
mỗi workflow giống nhau qua cả3 lượt. Mỗi workflow chạy process riêng, tuần tự,
không train/tuning trên reference, không GPT-2, không previous-text context.

Cùng official PhoWhisper-small revision
`a86b604c346caf7148c37512eafe783a16420adb`; native checkpoint và CT2 artifact có
provenance chung đã ghi ở [benchmark VietMed100](ct2-vietmed100-20261116.md).
Không đổi model/default production.

- **Native public:** API hiện tại, temperature fallback, timestamp-off, no VAD.
- **CT2 public-style:** beam1 tại temperature0, best_of5 khi fallback, temperature
  `[0,.2,.4,.6,.8,1]`, timestamp-off, no VAD. Đây là near-matched workflow,
  không khẳng định mọi chi tiết implementation hai engine giống hệt nhau.
- **CT2 long-form:** gọi API `transcribe_longform` hiện tại, Silero VAD, tối đa
  25s/chunk, padding0,2s, timestamp-on, beam1/temp0, context/retry off. So với
  CT2 public-style, thay đồng thời VAD/chunking/timestamp/fallback, không phải
  ablation riêng VAD.

Cả ba dùng PyAV decode/resample cùng WAV gốc mono24 kHz thành float32 mono16 kHz.
SHA waveform sau resample khớp giữa ba worker. Không ghi đè audio gốc. Reference
chỉ đi vào scorer, không được dùng làm prompt hay chọn tham số.

Timing đồng bộ CUDA, gồm decode/resample file và API inference, không gồm scoring,
hashing và serialization. Model preload/warmup bị loại cho native/CT2 public.
**API CT2 long-form hiện tạo lại CT2 model mỗi lần gọi; chi phí đó nằm trong thời
gian của workflow long-form.** Không lấy thời gian preload gần0 trong report
long-form làm thời gian nạp ASR: ở phase đó chưa nạp CT2. Warmup dùng15 giây đầu
của recording đầu, không có reference prompt và không tính vào thời gian đo.

## Chỉ số và đơn vị

- **WER** = `(Substitutions + Deletions + Insertions) / reference tokens`, báo %.
  Tiếng Việt được tách theo whitespace, gần đơn vị âm tiết, không word-segmenter.
- **CER** tương tự theo ký tự, **bao gồm khoảng trắng**.
- Chuẩn hóa NFC/casefold, dấu câu thành spaces, collapse whitespace; giữ dấu,
  chữ số, không harmonize thanh, không chuyển số/chỉnh glossary/đổi tên sản phẩm.
- **RTF** = inference seconds / audio seconds, không có đơn vị; thấp hơn tốt hơn.
  `1/RTF` là số lần nhanh hơn thời lượng audio, không phải tốc độ so với model khác.
- Corpus WER/CER gộp edit totals, không lấy trung bình hai tỷ lệ từng file.
- Các thời gian chính là median của3 lượt. Per-file median không nhất thiết cộng
  thành median corpus total. Chỉ2 recording, không dùng p95 làm SLA, không báo CI
  chất lượng hoặc kết luận tương đương/tổng quát hóa từ2 sample.3 lượt không làm
  tăng số recording độc lập.

## Kết quả gộp

| Workflow | WER % ↓ | CER % ↓ | Word S/D/I | Median tổng s ↓ | RTF ↓ |
|---|---:|---:|---|---:|---:|
| Native public | 16,4348 | 12,2501 | 195/179/75 | 53,2868 | 0,079145 |
| CT2 public-style | 15,8858 | 12,0405 | 189/171/74 | **23,1785** | **0,034426** |
| CT2 VAD/chunked | **14,7877** | **10,1022** | 225/100/79 | 26,6542 | 0,039589 |

Character S/D/I tương ứng: native333/759/311; CT2 public327/747/305;
CT2 long-form411/423/323.

CT2 public-style nhanh2,30× native theo ratio median totals trên máy/lượt này;
CT2 long-form nhanh2,00×. Không phải cam kết throughput concurrent/CPU/Lambda.

Tổng giây từng lượt:

- Native:44,8889 /53,2868 /63,3528.
- CT2 public:20,1747 /24,6967 /23,1785.
- CT2 long-form:26,0327 /26,6542 /27,4417.

Fixed-order sequential experiment và biến thiên nhiệt/clock/tải nền có thể ảnh
hưởng timing. Peak process RSS: native~2,071GB, CT2 public~2,351GB, CT2 long-form
~2,316GB (decimal); đây là high-water của toàn process với các thư viện chung,
không phải incremental weights hay peak VRAM. Chưa đo peak VRAM CT2 độc lập.

## Từng recording

| Row / workflow | WER % | CER % | Word S/D/I | Median s | RTF |
|---|---:|---:|---|---:|---:|
| 2665 native | 20,1117 | 14,5331 | 144/58/50 | 22,0739 | 0,066488 |
| 2665 CT2 public | **19,7127** | **14,1748** | 142/57/48 | **10,8488** | **0,032677** |
| 2665 CT2 VAD | 22,1868 | 15,4489 | 170/55/53 | 12,0860 | 0,036404 |
| 4382 native | 13,3198 | 10,4666 | 51/121/25 | 31,2129 | 0,091458 |
| 4382 CT2 public | 12,6437 | 10,3733 | 47/114/26 | **12,2345** | **0,035849** |
| 4382 CT2 VAD | **8,5193** | **5,9253** | 55/45/26 | 14,5681 | 0,042687 |

**Không có gain đồng đều:** long-form tốt hơn rõ trên4382 nhờ ít deletion hơn,
nhưng tăng substitution và làm xấu2665. Không quy mọi khác biệt cho VAD, cũng
không promote default dựa trên pooled score của chỉ2 file.

## Một số lỗi thực tế để nghe đối chiếu

Các ví dụ lấy từ text output thực và edit alignment, không phải ví dụ giả định.
Alignment của một từ có thể phân thành substitution+insertion vì cách tách token;
bảng dưới ghép lại context để dễ đọc. Các ví dụ không có word-level timestamp
reference; không gắn thời điểm chính xác cho lỗi dựa trên timestamp model.

| Sample / workflow | Reference người dùng | Model output / vấn đề |
|---|---|---|
| 4382 CT2 public và VAD | `máy trạm` | `máy chạm` |
| 4382 CT2 public | `thinkpad` | Nhiều biến thể: `thanh pát`, `thanh park`, `thanh bát` |
| 4382 CT2 public | `update các sản phẩm công nghệ` | `áp đất các sản phẩm công nghệ` |
| 2665 CT2 public và VAD | `chỗ nào là bàn phật` | Thành `chỗ nào là đồng phạm` ở context tương ứng |
| 4382 CT2 public | `năm mươi phần trăm máy cũ nhập từ trung quốc về việt nam đã bị thương lái thay thế` | Bỏ cả cụm19 tokens |
| 4382 CT2 VAD | `năm mươi phần trăm máy cũ...` | Còn `mươi phần trăm máy cũ...`, vẫn mất `năm` dù giữ được phần lớn đoạn bị public bỏ |

Một phần WER đến từ quy ước viết tên tiếng Anh/mã máy (`update`, `thinkpad`,
`iphone`, `p50`,...), không đồng nhất với tỷ lệ sai ý nghĩa. Nhưng các trường
hợp mất cụm dài hoặc sai giá trị số có rủi ro nội dung thật. Không tự ánh xạ
những biến thể đó về reference sau khi đã xem kết quả để làm đẹp main score.

## Timestamp long-form: có bất thường, chưa dùng làm phụ đề production

Không có gold timestamps, nên chưa đo được alignment MAE/IoU. Tuy vậy có cảnh
báo cấu trúc rõ: **37 whitespace tokens bị gán vào3,16–3,24s (80ms)** ở4382.
Cũng có107 tokens trong một khoảng160ms ở2665. Text accuracy và alignment
accuracy phải kiểm tra riêng; timestamp hợp lệ về min/max không chứng minh đúng.

Heuristic audit `span <0,2s` và `>=5 tokens` (có tolerance float) phát hiện:

-2665:14/25 segments đáng ngờ.
-4382:23/31 segments đáng ngờ.

Đây là structural sanity warning, không phải "timestamp error rate" đo bằng
human alignment. Giữ nguyên output để báo đúng thực trạng, không sửa timestamp
hoặc code inference trong benchmark để che lỗi. Chunk boundaries có thể phục vụ
khoanh vùng thô, không thay thế forced alignment/subtitle timestamps đáng tin.

VAD/chunking xử lý25 chunks/325,72s ở2665 và31 chunks/327,824s ở4382. Phần thời
gian không decode không mặc nhiên đều là silence: chưa human-audit speech recall.
Một chunk2665 bị gắn low_logprob; không retry vì GPT-2 tắt theo protocol.

## Artifacts và tái lập

Private artifacts (gitignored): `outputs/benchmarks/social2-human-20261116/`:

- `inputs.json`, `references/*.txt`: đúng reference snapshot người dùng sửa.
- `native-public/`, `ct2-public/`, `ct2-longform/`: hypotheses `.txt`, decode
  details, per-sample S/D/I và mọi edit-context trong `.json`,3 lượt mỗi file.
- `comparison.json`: metrics gộp/per-file, timing và timestamp-sanity warnings.
- `errors-first-repeat.csv`: toàn bộ edit blocks lượt đầu, UTF-8 BOM, có mode,
  sample ID, reference/hypothesis và context; các index là token index, không giây.
- `audit.py`: recompute scorer từ frozen references, kiểm tra toàn bộ18 outputs,
  byte hashes, paired IDs, pooled metrics và cùng resampled waveform giữa3worker.

Tái lập vào **output mới**, không tải lại transcript:

```sh
export PYTHONPATH=.:src
export LD_LIBRARY_PATH="$PWD/.venv-ct2-benchmark/lib/python3.14/site-packages/nvidia/cublas/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cudnn/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cu13/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
RUN=outputs/benchmarks/social2-human-rerun
.venv-ct2-benchmark/bin/python -m benchmarks.listening_pair --prepare --output "$RUN"
for mode in ct2-longform native-public ct2-public; do
  .venv-ct2-benchmark/bin/python -m benchmarks.listening_pair \
    --mode "$mode" --repeats 3 --output "$RUN"
done
```

Môi trường: RTX3050 Laptop4GB, CUDA FP16,4 CPU threads, batch1, seed42;
Python3.14.8, Torch2.14.1/cu130, Whisper20250625, faster-whisper1.2.1,
CT2 4.9.0, PyAV16.1.0, ONNX Runtime1.32.0, jiwer4.0.0, NumPy2.5.3.
Overlay `.venv-ct2-benchmark` chia sẻ stack đã có bằng`.pth`, không fully isolated.
HEAD`3c40a4b6fa3f4dc110b2787938739696cec149b1`, dirty=true; report lưu source
hashes thực tế, không dùng HEAD một mình làm bằng chứng tái lập.

Audit xác nhận reference hiện tại/snapshot, audio, model và source không đổi
trong quá trình benchmark; không ghi đè bất kỳ file transcript nguồn nào.
Targeted smoke3/3 đạt (0,018s), kiểm tra format/compile/diff whitespace đạt.
Không chạy toàn bộ regression suite; smoke không được dùng thay quality evidence.
