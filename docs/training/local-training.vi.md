# Tinh chỉnh PhoWhisper-small ngoại tuyến

[English](local-training.md) · **Tiếng Việt**

- Hướng dẫn này dùng **full fine-tuning FP32**, không phải LoRA. Xem [LoRA trên Kaggle](kaggle-training.vi.md) nếu chỉ tinh chỉnh decoder.
- Chạy ở thư mục gốc trong môi trường Python 3.11–3.12 riêng, cài PyTorch đúng phần cứng, `transformers==4.57.6`, `accelerate>=1.2,<2`, NumPy, SoundFile và `jiwer==4.0.0`. Không cài vào Lambda.
- Chuẩn bị snapshot HF Whisper **small** có weights, config, tokenizer và feature extractor. Loader chỉ đọc file cục bộ (`local_files_only=True`); giữ hash và revision gốc vì kiểm tra kiến trúc không chứng minh nguồn trọng số.

## Chuẩn bị dữ liệu

Mỗi split là một mảng JSON không rỗng:

```json
[{"id":"train-001","audio_path":"audio/001.wav","reference":"xin chào"}]
```

- Đường dẫn audio tính từ manifest. ID, đường dẫn tuyệt đối sau phân giải và SHA-256 phải duy nhất trong và giữa các split.
- Tách người nói/phiên thu ở bước tuyển dữ liệu; hash không phát hiện bản mã hóa hoặc đoạn trích khác của cùng bản ghi.
- Audio phải hữu hạn, mono 16 kHz, ≤ 30 giây. Bản chép phải vừa ngữ cảnh 448 token. Không tự resample hay cắt ngắn.

## Chạy huấn luyện và chấm test

```sh
python -m training.local.train --model /models/hf-small --train /data/train.json --validation /data/dev.json --output /runs/small-01 --device cpu --seed 42 --epochs 3 --batch 1 --accumulation 4
python -m training.local.train --model /models/hf-small --train /data/train.json --validation /data/dev.json --output /runs/small-01 --device cpu --seed 42 --epochs 3 --batch 1 --accumulation 4 --resume /runs/small-01/checkpoint-100
python -m training.local.evaluate --run /runs/small-01 --test /data/test.json --output /runs/small-01/test-report.json --device cpu
```

| Hạng mục | Quy tắc |
| --- | --- |
| Thiết bị | Mặc định CPU; `--device cuda` báo lỗi nếu không có CUDA. |
| Chọn checkpoint | Chỉ dùng validation loss thấp nhất ở cuối epoch, không nhận manifest test khi train. `best/` là snapshot HF. |
| Tiếp tục | Giữ thư mục đầu ra và provenance manifest. Checkpoint có optimizer, scheduler và RNG. Chỉ tăng tổng epoch nếu cần; việc này đổi lịch scheduler, không còn cùng quỹ đạo. Run mới không ghi đè thư mục đầu ra đang có dữ liệu. |
| Metadata | `selection.json`: checkpoint/điểm dev; `run.json`: hash manifest/audio, nguồn, seed; `epochs.json`: sự kiện epoch và lưu checkpoint. Giữ riêng tư vì có dấu vết dữ liệu và đường dẫn. |
| Test cuối | Từ chối trùng train/dev, báo WER/CER văn bản thô và dự đoán, không đổi checkpoint đã chọn. Không điều chỉnh model dựa vào test; seed không bảo đảm kết quả giống nhau trên mọi máy/phiên bản. |

## Xuất model

- Dùng `scripts.convert.convert_ct2` để chuyển `best/` sang artifact runtime hiện tại. Kiểm tra provenance và chất lượng trước khi thay model.
- `scripts.convert.convert_phowhisper` chỉ phục vụ định dạng native lịch sử; không đổi đuôi file HF thành `.pt`. Không chạy train hay chuyển đổi khi sửa tài liệu này.
- Trainer VietMed100 và luồng Kaggle cũ đã ngừng hỗ trợ; mã còn trong [Git](../archive/archive.vi.md). Không công bố dữ liệu/checkpoint cũ trong commit di chuyển tài liệu.
