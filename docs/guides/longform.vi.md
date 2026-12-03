# Phiên âm tệp dài với CTranslate2

- Đây là xử lý tệp, **không phải streaming**. Toàn bộ waveform nằm trong RAM.
- Runtime chỉ dùng faster-whisper/CT2 cục bộ; không tải trọng số, không chạy native/GPT-2 để thử lại.

## Cài đặt

```sh
pip install -e .
export PHOWHISPER_CT2_MODEL_PATH=/approved/ct2-small
export PHOWHISPER_DEVICE=cuda
export PHOWHISPER_COMPUTE_TYPE=float16
phowhisper-longform --audio recording.wav --output transcript.json
```

- CPU mặc định `int8`; CUDA mặc định `float16` và cần CUDA/cuBLAS/cuDNN tương thích. PyAV `16.1.0` dùng với faster-whisper `1.2.1`; suy luận không nạp PyTorch.
- Đường dẫn mặc định trên máy hiện tại: `models/official/ct2-preparation-20261116/ct2-small-fp32`. Có thể thay bằng biến môi trường hoặc `--ct2-model`.
- Chỉ chuyển snapshot HF đã duyệt bằng `scripts.convert.convert_ct2`; xác minh nguồn và hash, giữ `conversion.json`. Revision gốc: `a86b604c346caf7148c37512eafe783a16420adb`. Tệp `.pt` không phải artifact CT2.

## VAD và chia đoạn

| Bước | Cấu hình và giới hạn |
| --- | --- |
| Đọc audio | PyAV giải mã mono float32 16 kHz. Đầu vào mảng phải hữu hạn và trong `[-1,1]`. |
| Silero ONNX VAD | Im lặng tối thiểu 500 ms; ngưỡng và độ dài lời nói tối thiểu theo mặc định của model. Không tải qua Torch Hub. |
| Cửa sổ | Lõi lời nói tối đa 24,6 s, đoạn có đệm tối đa 25 s, đệm 200 ms. Chỉ gộp vùng gần nhau nếu còn ngân sách; kẹp đệm ở trung điểm để không chồng lấn. Có thể phải cắt cứng khi nói liên tục. |
| Dòng thời gian | Biên được lượng tử hóa một lần theo chỉ số mẫu tệp gốc. Các vùng lời nói đã phát hiện phải được bao phủ. JSON giữ `speech_regions` và `chunks`. |
| Chế độ mặc định | ASR nhận toàn bộ audio, VAD chỉ gợi ý điểm cắt. `--no-full-audio` hoặc `LongFormConfig(full_audio=False)` bỏ phần ngoài VAD; phần bị bỏ không nhất thiết là im lặng. |

## Giải mã và mốc thời gian

- Mặc định tiếng Việt, beam 1, `best_of=5` ở các lượt dự phòng nhiệt độ `[0,.2,.4,.6,.8,1]`; tắt timestamp token, mốc từng từ và VAD nội bộ. Không dùng bản tham chiếu làm prompt. Cache backend dùng chung theo đường dẫn/thiết bị/độ chính xác.
- `LongFormConfig(beam_size=5)` chỉ thay cấu hình từng yêu cầu; lượt dự phòng vẫn `best_of=5`. Trên 03/07/10, beam 5 giảm WER gộp 0,219 điểm phần trăm, chậm hơn 15,48% và tăng WER của 07. Xem [phép đo](../../reports/beam1-vs5-3samples-20261117.md).
- `timestamp_source="chunk"` là khoảng bao chính xác của **đoạn đầu vào**, không phải căn chỉnh câu/từ. Bỏ timestamp tổng hợp của backend text-only, vẫn kiểm tra mốc hữu hạn, đơn điệu và trong biên. Không tuyên bố căn chỉnh phụ đề nếu chưa kiểm chứng bằng nhãn thời gian hoặc aligner riêng.
- Lượt timestamp-token trước đây từng trả 19,76 s cho đoạn 8,944 s và 2 s cho đoạn 1,68 s. Xem [lần chạy lại hai tệp](../../reports/ct2-0307-repair-20261117.md).

## Bộ điều khiển giải mã thử nghiệm (mặc định tắt)

- Cờ `--decode-control` hoặc `LongFormConfig(decode_control=True)` yêu cầu beam 1 và tắt ngữ cảnh. Không dùng prompt mới, hotword, native hay GPT-2.
- Sau khi xong lượt đầu: gắn cờ chất lượng, logprob trung bình `< -0.35` hoặc đoạn `<= 2 s`. Ưu tiên cờ có sẵn, rồi số tín hiệu và điểm thấp. Ngân sách `floor(25% số đoạn)`, tối thiểu 1 nếu có đoạn. Chạy lại đúng khoảng âm thanh bằng beam 5, nhiệt độ 0, không fallback.
- Bỏ kết quả rỗng/bất thường. Nếu bản gốc không rỗng, từ chối đổi chuỗi chữ số hoặc số từ ngoài 75–125%; cần điểm hợp lệ và hoặc hết cờ mà điểm không giảm, hoặc logprob tăng ít nhất 0,08. Cơ chế này không bảo vệ số viết bằng chữ; phục hồi từ bản rỗng chưa được kiểm chứng.
- Lỗi giữ lượt đầu. JSON có `first_pass_text`, `chunks[].control`, điểm và lý do; `retry_status` gồm `selected_unverified`, `unchanged`, `rejected`, `failed`, `budget_skipped`.
- **Kết quả 01/07/10:** WER 27,2454% → 27,2685%, thời gian +7,65%; 20 lượt thử lại chỉ chọn một bản thay đổi và bản đó sai hơn. Giữ mặc định tắt. Xem [báo cáo](../../reports/decode-control-worst3-20261117.md).

## Ngữ cảnh và kiểm tra kết quả

- `--context` mặc định tắt. Chỉ lấy đuôi đoạn trước không có cờ, tối đa 32 từ tách khoảng trắng / 256 ký tự / 64 token Whisper. Đặt lại khi khoảng nghỉ ≥ 3 s hoặc đoạn có cờ. Ngữ cảnh có thể truyền lỗi.
- Văn bản rỗng, logprob thấp, lặp, tốc độ từ cao hoặc xung đột VAD/no-speech là tín hiệu cần kiểm tra, không phải xác suất đúng. `--rescore-hard` đã bỏ; API từ chối `rescore_hard=True` hoặc backend native.

## API và kiểm thử

```python
from phowhisper.longform import transcribe_longform
result = transcribe_longform("recording.wav")
```

- CLI từ chối ghi đè và tạo JSON riêng tư. Giới hạn tải lên/thời lượng và chính sách truy cập/lưu giữ phải áp ở bên ngoài API tệp. Không mở rộng giới hạn 30 s của Lambda.
- Smoke test dùng audio tổng hợp và model/VAD giả. Lần chạy 03/07 không xác thực đủ 10 bản ghi, hiệu năng CPU hay Lambda.

```sh
PYTHONPATH=.:src python -m unittest discover -s tests/smoke \
  -p test_ct2_runtime_smoke.py -v
PYTHONPATH=.:src python -m unittest discover -s tests/smoke \
  -p test_longform_smoke.py -v
```
