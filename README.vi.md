# PhoWhisper-Live

[English](README.md) · **Tiếng Việt**

**PhoWhisper-Live** dự án realtime-streaming transcript từ một mô hình Speech-To-Text xử lý offline `phowhisper`. Lớp streaming sẽ giải mã lại các cửa sổ âm thanh và gửi chữ tạm rồi chốt từng đoạn. Trọng số và kiến trúc encoder/decoder không đổi.


![PhoWhisper architecture](docs/assets/architecture/whisper-architecture.png)
![PhoWhisper-Live architecture](docs/assets/architecture/phowhisper-live-architecture-vi.svg)

## Demo Live

![Demo PhoWhisper Live: transcript tiếng Việt cập nhật trong Chrome](public/assets/PhoWhisper_Live_Demo_Video.gif)

[Bản ghi độ phân giải đầy đủ (WebM)](public/assets/PhoWhisper_Live_Demo_Video.webm). Video ghi lại bài test trên Chrome ở máy cục bộ, không phải bản triển khai AWS.

## Kiến trúc AWS production

![architeture production](public/assets/PhoWhisper_Live_Light_Deployment_Architecture.png)


## Tính năng

| Bạn muốn làm gì? | Dùng gì? |
| --- | --- |
| Phiên âm tệp tiếng Việt | `phowhisper --audio` hoặc `phowhisper.pipeline.transcribe` |
| Phiên âm bản ghi dài | `phowhisper-longform`, Silero VAD, JSON theo đoạn |
| Transcript realtime streaming | Next.js + TypeScript + AudioWorklet → WebSocket → FastAPI + CT2 |

## Benchmark

| Metric | Mô tả metric | Kết quả |
| --- | --- | --- |
| **CER · clip ngắn**| Tỷ lệ lỗi theo ký tự so với transcript chuẩn. | **5,82%** trên VietBud500 |
| **WER · clip ngắn** | Tỷ lệ lỗi theo đơn vị tách bằng khoảng trắng, tính cả thay, thiếu và thừa. | **7,85%** trên VietBud500 |
| **RTF** | Thời gian xử lý chia cho thời lượng audio; dưới 1 nghĩa là xử lý nhanh hơn tốc độ phát. | **0,045** trên VietMed100, trung vị **28,1 giây** để xử lý **625 giây audio** |
| **Tốc độ so với Whisper native** | So tổng thời gian phiên âm trên cùng 10 bản ghi dài và cùng GPU. | **CT2 nhanh 2,96×** trong **521,7 giây** so với **1.544,3 giây**. |
| **WER · bản ghi dài** | Chấm riêng trên bản ghi dài | **17,18% → 15,80%** trên 10 bản ghi dài |
| **p95 xử lý đoạn `final`** | Mốc thời gian xử lý mà khoảng 95% cửa sổ `final` không vượt quá trong phép đo | **2,06 giây** với CT2 CPU INT8 |

## Cài đặt

**1. Clone repo và cài runtime Python.**

```sh
git clone https://github.com/apase95/PhoWhisper-Live.git
cd PhoWhisper-Live
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

**2. Chuẩn bị artifact PhoWhisper-small CT2.**
- Runtime chỉ đọc model cục bộ, không tải trọng số khi suy luận
- Có thể dùng artifact CT2 đã xác minh, hoặc chuyển snapshot HF cục bộ của `vinai/PhoWhisper-small` tại revision `a86b604c346caf7148c37512eafe783a16420adb`

```sh
pip install -e '.[ct2-conversion]'
python -m scripts.convert.convert_ct2 --source /approved/hf-small \
  --output /models/ct2-small --quantization float32
export PHOWHISPER_CT2_MODEL_PATH=/models/ct2-small
```

## Chạy nhanh

```sh
phowhisper --audio audio.wav
phowhisper-longform --audio recording.wav --output transcript.json
```


## License

Mã nguồn do dự án sở hữu được cấp theo [giấy phép MIT](LICENSE). Giấy phép này không thay đổi điều khoản của mã, thư viện, hình ảnh, biểu tượng hoặc dữ liệu và chú thích benchmark từ bên thứ ba. [PhoWhisper-small của VinAI](https://huggingface.co/vinai/PhoWhisper-small) được công bố theo BSD 3-Clause. Hãy giữ lại các thông báo bắt buộc và kiểm tra điều khoản gốc trước khi phân phối model hoặc tài liệu bên thứ ba.
