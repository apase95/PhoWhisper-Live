# CT2 VAD/chunked: beam1 so với beam5 trên03/07/10 — 2026-11-17

## Phạm vi

Đã chạy2cấu hình×3recordings×1lượt=**6inference thành công**, không tải model,
không fine-tune, không glossary/hotwords hoặc chuẩn hóa đầu ra. Native/GPT-2 vẫn
tắt. Ba sample được chọn và thông báo trước khi chạy:03bản tin bóng đá,07trao
đổi nội thất/phòng gym,10hội thoại/tiểu phẩm. Đây không phải chọn mẫu ngẫu nhiên
hoặc tập test độc lập; không suy rộng sang cả10file hay mọi người nói.

Tổng1042,88s (17phút22,88s),4566reference whitespace tokens. Reference do người
dùng sửa, chưa independent human audit. Không đưa reference vào model hoặc chọn
tham số theo đáp án. Audio/reference nguồn không bị ghi đè.

## Cấu hình kiểm soát

- Official PhoWhisper-small revision`a86b604c346caf7148c37512eafe783a16420adb`,
  cùng CT2 artifact local trước đây.
- CT2 CUDA FP16 trên RTX3050Laptop4GB, batch1,4CPU threads, seed42.
- Silero VAD và planner giữ nguyên: max padded chunk25s, pad0,2s, min silence500ms,
  context off, timestamp-off. Output time là enclosing chunk interval.
- Cùng audio PyAV float32 mono16kHz, cùng waveform SHA, VAD regions và chunk
  boundaries:03=19chunks,07=60chunks,10=28chunks.
- Cấu hình duy nhất thay đổi: beam_size1→5. best_of5 và fallback
  `[0,.2,.4,.6,.8,1]` giữ nguyên. Theo faster-whisper1.2.1, beam_size áp dụng ở
  temperature0; khi fallback temperature>0, decoder chuyển sampling với
  beam_size1/num_hypotheses=best_of5. Không gọi đây là deterministic beam5 ở mọi
  chunk, và không khẳng định internal fallback paths giống nhau.
- Hai worker fresh process, tuần tự beam1trước beam5, model preload/warmup loại
  khỏi timing. Timing đồng bộ CUDA, gồm file decode/resample+API, không scorer/
  serialization/hash. Fixed-order/thermal/tải nền có thể ảnh hưởng kết quả tốc độ.

## Kết quả

WER/CER dùng chuẩn hóa scorer hiện có: NFC/casefold/punctuation-to-space/collapse
whitespace, giữ dấu/số, CER gồm spaces. Không sửa spelling output/gold. WER tiếng
Việt ở đây là whitespace-token error rate, không phải tỷ lệ sai ý nghĩa.

| Sample | Beam1 WER% | Beam5 WER% | Beam1 CER% | Beam5 CER% | Beam1 s | Beam5 s |
|---|---:|---:|---:|---:|---:|---:|
|03|6,1374|**5,9373**|3,7557|**3,6802**|59,1648|71,2153|
|07|**29,8000**|30,2667|18,4992|**18,2871**|73,8640|81,7026|
|10|29,2278|**28,3344**|18,3276|**18,1408**|61,2909|71,4826|
|**Gộp**|21,8353|**21,6163**|13,3458|**13,1894**|**194,3197**|224,4005|

Pooled tỷ lệ từ edit totals, không trung bình phần trăm từng file.

| Cấu hình | Word S/D/I | Tổng word edits | RTF |
|---|---|---:|---:|
|Beam1|702/173/122|997|0,18633|
|Beam5|688/177/122|987|0,21517|

Beam5 giảm**0,2190điểm phần trăm WER** (10edits), giảm0,1564điểm CER, nhưng tốn
thêm30,0808s/**15,48%**. Substitution giảm14, deletion tăng4, insertion không đổi.
07WER xấu hơn0,4667điểm, dù CER tốt hơn: không được chỉ chọn một metric để nói
beam5thắng mọi file. Không có CI hay kết luận statistical significance với3file.

**Quyết định:** giữ mặc định beam1. Beam5 chỉ là tùy chọn thử nghiệm, chưa có đủ
bằng chứng gọi nó là mode luôn chính xác hơn. Khi compute hạn chế, dùng diversity
của pretrained ASR khác kiến trúc có thể đáng thử hơn tăng search toàn bộ file;
đó mới là giả thuyết, chưa có kết quả hybrid trong báo cáo này.

## Thay đổi code tối thiểu

`LongFormConfig(beam_size=...)`, backend nhận beam theo request; không lưu beam
trên cached model. Giá trị mặc định1 giữ nguyên. Benchmark runner thêm
`--beam-size {1,3,5}` và ghi đúng config trong report. Không thêm UI feature,
không phục hồi topic hoặc native.

```python
from phowhisper.longform import LongFormConfig, transcribe_longform
result = transcribe_longform(
    "audio.wav", config=LongFormConfig(beam_size=5),
    device="cuda", compute_type="float16",
)
```

## Tái lập và artifacts

Private artifacts: `outputs/benchmarks/beam1-vs5-031007-20261117/` gồm
`beam1/`, `beam5/`, comparison JSON/CSV, paired audit`compare.py`, source snapshots
và RED smoke log. Không ghi đè audio/transcript/manifest nguồn.

```sh
export PYTHONPATH=.:src
export LD_LIBRARY_PATH="$PWD/.venv-ct2-benchmark/lib/python3.14/site-packages/nvidia/cublas/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cudnn/lib:$PWD/.venv/lib/python3.14/site-packages/nvidia/cu13/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
for BEAM in 1 5; do
  RUN="outputs/benchmarks/beam-rerun-new/beam$BEAM"
  .venv-ct2-benchmark/bin/python -m benchmarks.listening_pair --prepare \
    --samples 03 07 10 --data data/benchmark/vi-speech-ytb-listening-10 --output "$RUN"
  .venv-ct2-benchmark/bin/python -m benchmarks.listening_pair \
    --mode ct2-longform --beam-size "$BEAM" --repeats 1 --output "$RUN"
  .venv-ct2-benchmark/bin/python -m benchmarks.analyze_listening "$RUN" \
    --modes ct2-longform
done
```

Output phải mới. Môi trường Python3.14.8, Torch2.14.1, faster-whisper1.2.1,
CT2 4.9.0, PyAV16.1.0, ONNX Runtime1.32.0, jiwer4.0.0, NumPy2.5.3. Venv overlay
không fully isolated; ghi versions/hash/git dirty state trong từng report.

Checks: RED smoke trước thay đổi lỗi thiếu beam option; GREEN2/2đạt trong0,002s.
Targeted selection5smoke files:31tests,13subtests đạt trong1,35s; không full suite.
Final named selection10files:56tests/13subtests đạt trong4,72s; có2warning
Gradio6/theme của overlay (web extra pin5.49.1), không full regression suite.
Ruff0.14.5 format-check3files, compileall và diff whitespace đạt. Paired audit recompute mọi
score, kiểm tra input/model/source hashes, decode config, VAD và chunk pairing.
Không benchmark thêm mô hình mới; phần nghiên cứu pretrained models nằm ở
[report riêng](pretrained-asr-hybrid-options-20261117.md).
