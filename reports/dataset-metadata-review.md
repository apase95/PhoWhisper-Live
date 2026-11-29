# Rà soát metadata: YODAS2 vi000, ML4USpeech và VietMed

Phạm vi: chỉ HTTP metadata/dataset cards, CSV/XLSX và JSON transcript; không tải
archive/audio, không decode audio, không benchmark và không thay đổi model.
Các duration/sampling rate dưới đây là **khai báo metadata**, không phải kết quả
đo file audio. Số liệu không chứng minh quyền sử dụng từng recording.

## 1. YODAS2 vi000

Revision được kiểm tra: `631fc446cb1a41ee93a1d390a167c6e08c2597a3`.

Nguồn:

- [Card](https://huggingface.co/datasets/espnet/yodas2/blob/631fc446cb1a41ee93a1d390a167c6e08c2597a3/README.md)
- [Loader, chỉ đọc code; không chạy](https://huggingface.co/datasets/espnet/yodas2/blob/631fc446cb1a41ee93a1d390a167c6e08c2597a3/yodas2.py)
- [Duration metadata](https://huggingface.co/datasets/espnet/yodas2/tree/631fc446cb1a41ee93a1d390a167c6e08c2597a3/data/vi000/duration)
- [Transcript metadata](https://huggingface.co/datasets/espnet/yodas2/tree/631fc446cb1a41ee93a1d390a167c6e08c2597a3/data/vi000/text)
- [Audio inventory, chỉ đọc danh sách và size](https://huggingface.co/datasets/espnet/yodas2/tree/631fc446cb1a41ee93a1d390a167c6e08c2597a3/data/vi000/audio)
- [YODAS gốc giải thích manual captions](https://huggingface.co/datasets/espnet/yodas)

### Inventory và quét toàn bộ duration

`vi000` là config/subset, không phải một file archive. `meta.py` ghi465 và repo
có đủ465 file ở mỗi nhóm audio/duration/text. 465 là số archive, **không phải số
video**.

Đã đọc465/465 duration TXT thành công, tổng459.070 bytes; parse mọi dòng theo
`video_id duration_seconds`, kiểm tra ID unique. Kết quả:

| Thuộc tính | Theo metadata |
|---|---:|
| Số dòng / video ID duy nhất | 24.097 / 24.097 |
| ID trùng | 0 |
| Duration <300 s | 9.085 |
| Duration 300–600 s, inclusive | **5.947** |
| Duration >600 s | 9.065 |
| Median duration | 427,21 s |
| Min / max | 3,18 / 8.195,88 s |
| Tổng duration | 17.116.218,84 s ≈4.754,51 giờ |

Không dùng con số779,854 giờ của `vi000` trong **YODAS gốc** để mô tả duration
nguyên video của **YODAS2**. Hai kiểu đóng gói và thống kê khác nhau; ở đây chỉ
khẳng định tổng các giá trị duration YODAS2 đã đọc, chưa đo WAV.

Card/loader khai báo audio nguyên video24 kHz và schema gồm `id`, `video_id`,
`duration`, `audio`, `utterances` (`utt_id`, `text`, `start`, `end`). `video_id`
là ID nội bộ, không mặc định là YouTube ID. Không có topic/title/channel/speaker
hoặc nhãn verified spoken-language trong schema loader đã đọc. Loader chỉ tạo
split `train`, không có official dev/test trong code này.

Audio inventory có465 `.tar.gz`, tổng687.319.500.967 bytes (~687,32 GB decimal),
trong khi465 JSON transcript tổng75.779.972 bytes (~75,78 MB). Không tải audio.
Archive đầu tiên khoảng1,405 GB. `streaming=True` không cung cấp random access
đảm bảo chỉ tải riêng20 clip mong muốn trong tar.gz; loader vẫn duyệt archive.

### Kiểm tra transcript thực tế: chỉ3/465 file

Đọc `text/00000000.json`, `00000001.json`, `00000002.json`, tổng616.456 bytes.
Join với duration theo `audio_id`, lấy tất cả43 video dài300–600 s trong ba file:

- 6 có dict `text` rỗng.
- 30 có tối đa5 caption entries, **bao gồm6 trường hợp rỗng**.
- 28 có tổng hợp khoảng caption hợp nhất dưới10% duration video.
- Chỉ5 có ít nhất50 caption entries; con số này không chứng minh gold quality.

Đây là thống kê của43 ứng viên trong3 archive đầu, **không phải tỷ lệ ước lượng
của toàn bộ24.097 video hay5.947 ứng viên**. Caption coverage được tính bằng
union các khoảng timestamp, clip vào[0,duration]; coverage thấp không tự động
chứng minh thiếu speech vì chưa nghe audio, còn coverage cao không chứng minh
text là transcript đúng.

Ví dụ kiểm chứng trực tiếp:

| Video ID | Duration s | Caption entries | Quan sát metadata |
|---|---:|---:|---|
| `Y0QoWqaTjcI` | 363,68 | 0 | Không có text để làm reference ASR |
| `Y1YeIOA09Dy` | 317,24 | 1 | Một câu ngắn về kế toán cho hơn5 phút |
| `YxM8_oRIJoE` | 591,90 | 1 | Một câu về sự kiện biên phòng, không phải transcript đầy đủ đã xác nhận |
| `Yq_5VcchcjA` | 428,86 | 83 | Nhiều caption tiếng Anh, dù nằm trong `vi000` |
| `YEOqYf2DxGc` | 361,23 | 71 | Caption đầu tiếng Việt và nhiều đoạn tiếng Pháp |
| `Y78D6gMwY1E` | 594,81 | 89 | Bình luận bóng đá/soi kèo trong text; không tự coi là mẫu đời sống trung tính |

`vi000` thuộc nhóm manual-caption theo quy ước của YODAS. Tác giả định nghĩa
manual là caption được uploader cung cấp, **không bảo đảm người nghe chép tay**.
Không thể suy từ nhãn này ra transcript verbatim/gold, tiếng nói thực tế là tiếng
Việt, hay domain là xã hội. Không kết luận audio nói ngôn ngữ nào nếu chưa nghe.

License card: CC-BY-3.0; tác giả nói đã thu video có CC. Cần kiểm tra quyền và
attribution nguồn recording trước khi thu thập/phân phối benchmark.

**Kết luận:** có rất nhiều ứng viên đúng thời lượng theo metadata, nhưng không
phải benchmark ASR social dùng ngay. Cần lọc text/ngôn ngữ/chủ đề, rồi nghe và
hiệu đính reference. Chưa xác nhận10–20 mẫu đạt đồng thời các điều kiện đó.

## 2. ML4USpeech/vietnamese-long-dataset

Revision: `bc9570b5d6ae5927b55aea76b77ae098d7b2b423`.

- [Repo](https://huggingface.co/datasets/ML4USpeech/vietnamese-long-dataset/tree/bc9570b5d6ae5927b55aea76b77ae098d7b2b423)
- [Audio metadata CSV](https://huggingface.co/datasets/ML4USpeech/vietnamese-long-dataset/blob/bc9570b5d6ae5927b55aea76b77ae098d7b2b423/2_speaker/audio_metadata.csv)
- [Video/speaker identity CSV](https://huggingface.co/datasets/ML4USpeech/vietnamese-long-dataset/blob/bc9570b5d6ae5927b55aea76b77ae098d7b2b423/2_speaker/video_identity.csv)

Đã đọc hai CSV và nội dung XML trong XLSX87.633 bytes, không chạy code workbook.

- Repo inventory:159 WAV, tổng96.762.734.654 bytes; ngoài audio chỉ có CSV,
  XLSX, `.gitattributes` và `.DS_Store`. Không thấy file transcript/timestamp ASR.
- `audio_metadata.csv`:115 rows nhưng chỉ95 unique file IDs;20 nhóm lặp, mỗi
  nhóm lặp cùng duration và video URL, không phải20 recording mới.
-95 ID này đều có WAV trong repo;64 WAV khác chưa có duration trong CSV đó.
- Metadata của95 unique recording:48 kHz, min820,0359 s (~13p40s),
  max6.504,5711 s (~108p25s), median2.774,4131 s (~46p14s), tổng78,8669 giờ.
  **Không có bản ghi300–600 s trong95 ID có duration**. Chưa biết duration của64
  WAV còn lại; không kết luận cả dataset không có file5–10 phút.
- `video_identity.csv`:114 unique IDs, có YouTube URL thực, hai speaker và mô
  tả giới tính/vùng giọng/độ tuổi, một số ghi chú tiếng nền. Có25 rows gắn tên
  Zing Podcast trong cột speaker2, cùng các host/khách mời podcast/phỏng vấn khác.
- XLSX có115 nonempty rows kể cả header; chỉ sáu cột identity/speaker/mô tả/Note
  có dữ liệu, không phải bảng transcript ASR ẩn trong workbook.
- Không có README/license file trong inventory đã kiểm tra; API không trả card
  license. Public/gated=false không có nghĩa tự động được phép dùng thương mại.

**Kết luận:** bằng chứng về nguồn podcast/phỏng vấn rõ hơn YODAS2, nên đáng cân
nhắc về độ khớp domain hội thoại/social. Nhưng cần xác minh nội dung cụ thể,
license, hoàn thiện mapping và tạo reference. Muốn sample5–10 phút có thể cần
crop liên tục từ recording dài, ghi offset và chép reference tương ứng; không
khẳng định hiện đã có bộ ASR có nhãn sẵn.

## 3. VietMed / VietMed-Sum

[Card VietMed](https://huggingface.co/datasets/leduckhai/VietMed) xác định domain
y tế; schema HF theo utterance, có speaker/accent/recording condition/ICD10.
Card mô tả16 giờ labeled và các nguồn unlabeled lớn hơn, bao gồm general-domain,
nhưng không chứng minh có bộ social long-form5–10 phút với gold reference sẵn.
Không lấy phần general-domain **unlabeled** làm benchmark WER có nhãn.

[VietMed-Sum](https://huggingface.co/datasets/leduckhai/VietMed-Sum) là hướng
summarization; summary không phải transcript verbatim. Chưa xác nhận packaging
recording gốc5–10 phút cùng full ASR reference chỉ từ card. Với mục tiêu social,
không ưu tiên nguồn này làm bộ chốt chất lượng.

## Điều chỉnh khuyến nghị

Không giữ cách nói "YODAS2 vi000 là ưu tiên1" mà thiếu điều kiện:

- Nếu ưu tiên nguồn **nhiều recording đúng thời lượng và có caption để sàng lọc**:
  tiếp tục điều tra YODAS2, nhưng không lấy ngẫu nhiên caption làm gold.
- Nếu ưu tiên **podcast/hội thoại đời sống** và chấp nhận làm reference: ML4USpeech
  có metadata nguồn cụ thể hơn; chỉ thu thập sau khi rõ quyền sử dụng và mapping.
- Nếu yêu cầu **10–20 file social5–10 phút, có gold transcript dùng ngay**: hiện
  chưa có nguồn nào trong ba nguồn được xác nhận đạt yêu cầu đó.

Ưu tiên tiếp theo là chất lượng reference, domain và quyền sử dụng, không phải
số giờ dataset hay nhãn "manual". Chưa tải audio hoặc thay đổi model.
