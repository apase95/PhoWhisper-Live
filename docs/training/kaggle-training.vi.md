# PhoWhisper-small LoRA pilot trên Kaggle

[English](kaggle-training.md) · **Tiếng Việt**

Pipeline mới độc lập với `training.local.train` (full fine-tune FP32). Không tự
upload dữ liệu, tạo notebook trên tài khoản, hoặc chạy cloud job. Không dùng
Kaggle token trong notebook; MCP trên máy cá nhân không phải dependency training.

## 1. Môi trường

Dùng Python >=3.11; ưu tiên image Python 3.11–3.12 nếu chọn được. Trước khi import
Transformers/PEFT:

```bash
python -m pip install -r requirements-lora.txt pytest==9.0.1
```

Giữ Torch/CUDA có sẵn nếu đáp ứng `torch>=2.6`; không dùng `pip install -U` toàn bộ
stack. Transformers **4.57.6**, PEFT **0.18.1**. Chỉ install requirements training,
không cần cài package inference/Gradio/CT2. Đã kiểm thử CPU với Torch 2.14.1,
Transformers 4.57.6, PEFT 0.18.1 và Accelerate 1.12.0; không đồng nghĩa đã benchmark
T4. Notebook dùng subprocess nên thư viện đã import trong kernel không ảnh hưởng
process train; nếu tự chạy inline sau khi đổi package, restart kernel.

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  tests/unit/test_lora.py tests/unit/test_local_training.py
```

Tests dùng model/audio tổng hợp; không tải weights hoặc corpus. Có kiểm tra gradient
chỉ ở decoder LoRA, save/reload/merge parity, feature-cache invalidation, lựa chọn
best dev WER, test evaluator và resume sau đổi đường dẫn. Resume được so adapter
weights với run liên tục, không chỉ kiểm tra file tồn tại.

## 2. Chuẩn bị input, chưa bật GPU

### Model gốc

Dùng snapshot HF gốc, chứa `config.json`, `model.safetensors`, tokenizer,
preprocessor và generation config. Có thể dùng snapshot đã có tại:

```text
models/official/ct2-preparation-20261116/hf-small/
```

Đây chỉ là đường dẫn local của dự án. Giữ snapshot nguyên vẹn khi copy sang Kaggle;
không dùng CT2 `model.bin`. Trainer chỉ nhận Whisper-small (768, 12 encoder và
12 decoder layers), chỉ load file local, không tự download checkpoint.

### Tập dữ liệu thử nghiệm

**Trước tiên kiểm tra quyền sử dụng nguồn và xử lý/cloud upload.** ViMD ghi
CC BY-NC-ND-4.0; private storage không thay thế điều khoản. Script bắt buộc xác
nhận `--acknowledge-license`, không coi flag này là giấy phép được cấp thêm.

Sau khi được phép, chạy CPU ở máy chuẩn bị dữ liệu:

```bash
python -m training.prepare_pilot \
  --model models/official/ct2-preparation-20261116/hf-small \
  --output /path/to/new-vimd-pilot-55m \
  --acknowledge-license
```

Mặc định: pinned `nguyendv02/ViMD_Dataset` revision
`3a5b30157034e7eadd5c75fae1a820c6f9383398`, official `train/valid/test`, mục tiêu
40/7.5/7.5 phút. Chia đều thời lượng North/Central/South, giới hạn thời lượng mỗi
speaker, không cắt câu để đủ quota. Mỗi region có thể vượt mục tiêu tối đa một
utterance (<30 giây). Đây là pilot cân vùng theo thứ tự nguồn, **không phải sample
ngẫu nhiên đại diện corpus**. Nghe audit audio/transcript trước train.

HF streaming chỉ ở bước này; Parquet có thể tải hàng trăm MB đến nhiều GB. Scan
bound `--max-candidates` không phải giới hạn byte/download. Nếu thiếu quota hoặc
speaker/audio/hash overlap giữa splits, script dừng và giữ `INCOMPLETE.json`:
**không train/upload như một export hoàn chỉnh**. Sửa nguồn rồi chạy vào directory
mới. Không tự xoá dữ liệu partial.

Có thể thay streaming bằng candidate manifests đã có tại local:

```bash
python -m training.prepare_pilot --model /path/to/hf-small \
  --candidates /path/to/candidate-manifests --output /path/to/new-pilot \
  --acknowledge-license
```

Thư mục candidates chứa `train.json`, `validation.json`, `test.json`. Mỗi file là
JSON array, paths tương đối theo manifest:

```json
[
  {
    "id": "utterance-001",
    "audio_path": "audio/utterance-001.wav",
    "reference": "nội dung phiên âm",
    "speaker_id": "speaker-001",
    "region": "North"
  }
]
```

`session_id` tuỳ chọn và được giữ lại/kiểm tra split. Speaker IDs phải định danh
cùng người nói trên toàn bộ source, không tự prefix theo split để che leakage.
Script decode bằng SoundFile, downmix mono, resample 16 kHz, xuất WAV PCM16; bỏ
utterance >30 giây hoặc transcript >448 tokens. Không truncate nhãn/cắt audio.
Giữ clip IDs, speaker/region, duration, hashes và source/revision trong provenance.

### Kết quả chuẩn bị dữ liệu

```text
vimd-pilot-55m/
  audio/*.wav
  train.json
  validation.json
  test.json
  provenance.json
```

Khoảng 106 MB audio cho 55 phút, chưa tính overhead/cache. Input loader xác minh
SHA256 nếu manifest có cung cấp; chống trùng ID, path, hash, speaker/session giữa
splits. Feature cache dựa trên audio hash, transcript, processor/tokenizer settings
và versions; không decode/tính log-Mel lại mỗi epoch. Cache trên disk, không giữ cả
corpus trong RAM.

## 3. Đưa code hiện tại lên Kaggle

Repo có thay đổi chưa commit: clone GitHub hoặc `git archive HEAD` sẽ bỏ sót chúng.
Đóng gói đúng working tree bằng whitelist, **không** zip cả repo/secrets/model cache:

```bash
zip -r /tmp/phowhisper-kaggle-code.zip \
  training requirements-lora.txt notebooks docs/training/kaggle-training.vi.md \
  tests/unit/test_lora.py tests/unit/test_local_training.py \
  -x '*/__pycache__/*'
```

Upload code, approved subset và HF base thành private Kaggle inputs. Giải nén code
nếu Kaggle chưa giải nén. Import `notebooks/kaggle_lora.ipynb`, sửa `CODE`, `BASE`,
`DATA` đúng vị trí thực tế dưới `/kaggle/input` (hoặc code đã giải nén vào working).
Không đưa `kaggle.env`, API key hay toàn bộ home/config vào gói.

Chọn GPU, bật Internet cho pip nếu chưa attach wheels. Notebook kiểm tra `nvidia-smi`
và CUDA thực tế; không mặc định Kaggle luôn cấp T4/quota. Dùng một GPU ngay cả khi
được cấp hai T4: `CUDA_VISIBLE_DEVICES=0` phải đặt trước import Torch.

## 4. Kiểm thử nhanh và huấn luyện

Notebook tự chạy synthetic CPU tests, rồi một **batch thật trên GPU**: kiểm tra AMP
loss/gradient hữu hạn, frozen base không có gradient, adapter có optimizer update;
report peak allocated CUDA memory. Không lưu weights smoke vào base model.

### Lệnh tương đương

```bash
CUDA_VISIBLE_DEVICES=0 python -m training.lora smoke \
  --model /kaggle/input/base/hf-small \
  --train /kaggle/input/pilot/train.json --device cuda --batch 4

CUDA_VISIBLE_DEVICES=0 python -m training.lora train \
  --model /kaggle/input/base/hf-small \
  --train /kaggle/input/pilot/train.json \
  --validation /kaggle/input/pilot/validation.json \
  --output /kaggle/working/runs/pilot-01 \
  --cache /kaggle/working/mel-cache \
  --device cuda --epochs 5 --batch 4 --accumulation 2 --learning-rate 1e-4
```

### Cấu hình thử nghiệm

| Mục | Thiết lập |
| --- | --- |
| LoRA | Đóng băng model gốc/encoder. Chỉ thêm LoRA vào q/v của self-attention và cross-attention phía decoder: r=4, alpha=8, dropout=0,05. Tắt SpecAugment. |
| GPU | T4 dùng FP16, không BF16. Đặt `CUDA_VISIBLE_DEVICES` nếu thấy nhiều GPU. Không cần DDP/QLoRA hoặc gradient checkpointing. |
| Batch | Hiệu dụng 8; nếu hết bộ nhớ, tạo lượt mới với batch 2 và accumulation 4, rồi kiểm thử lại. |
| CPU | `--device cpu`, không AMP. |

LR 1e-4 là điểm bắt đầu cho pilot, không phải giá trị đã tối ưu. Đo vài chục steps
để dự toán thời gian; chưa có benchmark training T4. Dataset nhỏ dễ overfit.

Baseline dev được đánh giá trước train (LoRA B khởi tạo zero); dev WER chọn best
mỗi epoch. Decoding greedy, Vietnamese/transcribe, max length 448. WER/CER dùng raw
text + jiwer default transforms; không so trực tiếp với benchmark có normalization
khác. Test không tham gia selection.

## 5. Chấm test, tiếp tục và lưu kết quả

Sau khi chọn best, đo test cho adapter và baseline với cùng pipeline:

```bash
python -m training.lora evaluate --model /kaggle/input/base/hf-small \
  --run /kaggle/working/runs/pilot-01 --test /kaggle/input/pilot/test.json \
  --cache /kaggle/working/mel-cache --device cuda \
  --output /kaggle/working/runs/pilot-01/test-adapter.json
# Chạy lại với --baseline và output mới test-baseline.json.
```

JSON chứa predictions, WER/CER và test identities. Không overwrite report đã có.

Run lưu `run.json` (base/data hashes, options, package versions), `baseline-dev.json`,
Trainer `checkpoint-*` (adapter, optimizer, scheduler, RNG, state), `selection.json`
và `best/` (adapter + processor). Adapter riêng **không đủ để resume**.

Để resume, copy **toàn bộ run** gồm best/checkpoints/provenance về working, giữ
base và dữ liệu có nội dung giống hệt; có thể thay absolute paths. Chạy lệnh train
cùng options/epochs/versions, thêm:

```text
--resume /kaggle/working/runs/pilot-01/checkpoint-25
```

Không đổi tổng số epoch, batch/accumulation/LR giữa chừng vì scheduler horizon đã
được chốt. Tên checkpoint best được remap sang directory run mới. Không bỏ qua
provenance mismatch để ép resume; bắt đầu run mới nếu cố ý thay recipe.

Cuối phiên: **Save Version với outputs**, kiểm tra checkpoint thực sự được lưu và
download bản sao. Interactive `/kaggle/working` không phải persistent storage.
Notebook lưu thêm `pip freeze` khi train hoàn tất. Không public dữ liệu/adapter khi
chưa xác nhận quyền.

## 6. Hợp nhất adapter và triển khai

```bash
python -m training.lora merge --model /path/to/original-hf-small \
  --run /path/to/pilot-01 --output /path/to/NEW-merged-hf --device cpu
python scripts/convert/convert_ct2.py --help
```

Merge tạo dense HF safetensors trong directory mới, không ghi đè baseline hoặc run.
Sau convert CT2, đo parity/WER bằng cùng audio/decoding/normalization trước deploy.
