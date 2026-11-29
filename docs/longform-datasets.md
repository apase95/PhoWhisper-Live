# Đề xuất dataset tiếng Việt cho benchmark long-form

> **Cập nhật sau khi đọc metadata thực:** xem [metadata audit](../reports/dataset-metadata-review.md).
> YODAS2 vi000 có5.947 video ID được khai báo dài5–10 phút, nhưng caption mẫu
> kiểm tra có nhiều trường hợp rỗng/thưa/trộn ngôn ngữ, không phải gold ASR sẵn.
> ML4USpeech có nguồn podcast cụ thể, song thiếu transcript/license rõ ràng và
> CSV duration chỉ bao phủ95/159 WAV. Không nguồn nào đã được xác nhận cung cấp
> sẵn10–20 mẫu social5–10 phút cùng gold reference. Phần dưới là shortlist ban
> đầu; ưu tiên/khoảng trống thông tin cũ được thay thế bởi audit trên. Chưa tải audio.

**Phạm vi:** chỉ tìm nguồn và đọc dataset card/API metadata công khai. Không tải
file audio, shard/parquet, transcript dataset, không decode, không chạy benchmark.
Chưa chọn ra 10–20 file cụ thể và chưa xác nhận thời lượng thực của từng file.
Đọc README/metadata qua HTTP không đồng nghĩa đã có quyền sử dụng mọi recording.

## Ưu tiên theo domain xã hội / lời nói thường ngày

**Chọn YODAS2 `vi000` làm nguồn ưu tiên số 1 để lập shortlist**, không chọn
VietMed làm benchmark chính cho domain này. YODAS2 là kho đa chủ đề: có video
nguyên bản và transcript/timeline, nhưng tên shard tiếng Việt không bảo đảm
nội dung social hoặc lời nói tự nhiên. Cần tuyển mẫu theo chủ đề và kiểu nói.

| Nguồn | Phù hợp mục tiêu social | Quyết định |
|---|---|---|
| YODAS2 vi000 | Tiềm năng cao nhất trong ba nguồn; video-level, đa chủ đề | Ưu tiên lập shortlist và kiểm tra reference |
| ML4USpeech/vietnamese-long-dataset | Chưa xác minh chủ đề, duration, nhãn và license | Chỉ dự phòng; không tự gọi là corpus social/hội thoại đạt chuẩn |
| VietMed / VietMed-Sum | Y tế, nhiều thuật ngữ chuyên ngành; lệch domain đích | Chỉ sanity check kỹ thuật/domain-shift, không làm bộ chốt production social |

Gợi ý tuyển **15 recording × 5–10 phút** (đây là quota đề xuất, chưa phải file
đã tìm và xác nhận): 6 hội thoại/phỏng vấn đời sống, 6 podcast/chia sẻ trải nghiệm
cá nhân và 3 thảo luận vấn đề xã hội. Chủ đề có thể là công việc, gia đình,
giáo dục, quan hệ, văn hóa, đời sống đô thị, chi phí sinh hoạt. Ưu tiên lời nói
tự nhiên, ngập ngừng, tự sửa câu và chuyển lượt; hạn chế bản tin đọc kịch bản,
quảng cáo, đọc sách, ca nhạc. Cân bằng vùng giọng, tiếng nền và chồng lời.

Không có bằng chứng metadata đã xem chứa đủ topic/channel labels để lọc tự động.
`video_id` của YODAS2 là ID nội bộ, không mặc định là YouTube ID. Chỉ tách theo
kênh/người nói khi nguồn thực sự cung cấp hoặc đã xác minh được các identity đó;
tối thiểu phải tách theo recording. Trước khi lấy audio, kiểm tra có đủ300–600 s,
coverage transcript, nguồn/quyền sử dụng và phương thức truy cập có giới hạn.
Nếu phụ đề tóm lược hoặc bỏ tiếng đệm, cần người nghe hiệu đính để đo ASR verbatim.
Nếu không có quyền/reference phù hợp, recording nội bộ có consent và transcript
thủ công đúng domain tốt hơn việc buộc dùng một corpus y tế sẵn có.

VietMed100 đã được benchmark riêng cho runtime CT2, không phải bằng chứng phù
hợp social; xem [kết quả short-clip](../reports/ct2-vietmed100-20261116.md).
Không tải thêm bất kỳ dataset social nào trong bước giải thích/lập shortlist.

## 1. YODAS2 — ưu tiên số 1

- Nguồn: <https://huggingface.co/datasets/espnet/yodas2>
- Dataset card: audio **nguyên video, không segment**, 24 kHz; có `duration`,
  `utterances[].text`, `utterances[].start/end`.
- Đã kiểm tra metadata repo: có `data/vi000`, `data/vi100`, `data/vi101`;
  `meta.py` cũng liệt kê ba cấu hình này. Revision repo quan sát:
  `631fc446cb1a41ee93a1d390a167c6e08c2597a3`.
- Card YODAS gốc phân biệt `*000` là caption do người dùng cung cấp, `*100` trở
  lên là automatic captions. Ưu tiên **vi000** để lập shortlist, nhưng caption
  do người dùng cung cấp **không bảo đảm** đã được người nghe chép chính xác.
- Cách chọn sau khi được phép: lọc 300 <= duration <= 600 giây, lấy 10–20
  video khác nhau, hạn chế trùng kênh/người nói. Nếu ít file đúng khung, đề xuất
  cửa sổ liên tục 5–10 phút của video dài hơn, ghi rõ offset và không cắt giữa từ.
- License trên card: CC-BY-3.0; tác giả nói chỉ thu video có CC. Vẫn cần kiểm tra
  attribution, điều khoản video/recording và quyền phân phối trước khi dùng.
- Cảnh báo: chưa xác nhận có đủ 10–20 recording tiếng Việt đúng 5–10 phút;
  phải kiểm tra coverage, nhạc/nhiễu và nghe hiệu đính reference trước khi chấm.
  Không mặc định subtitles là gold; không dùng automatic captions làm gold.
- YODAS2 có dataset loader cũ. Không tự bật `trust_remote_code` hay chạy loader
  chưa review; khi thu thập sau này cần chọn phương thức đọc an toàn, giới hạn
  số file/byte và pin revision. Không tải cả shard chỉ để lấy vài mẫu.

**Vì sao phù hợp:** có cấu trúc long-form thật và timeline reference, tốt hơn
việc nối ngẫu nhiên nhiều utterance ngắn để giả lập một hội thoại dài.

## 2. ML4USpeech/vietnamese-long-dataset — ứng viên hội thoại, cần xác minh thêm

- Nguồn: <https://huggingface.co/datasets/ML4USpeech/vietnamese-long-dataset>
- API metadata công khai cho thấy nhiều WAV trong `2_speaker/audio/`, cùng
  `2_speaker/audio_metadata.csv`, `2_speaker/data.xlsx`, `video_identity.csv`.
- Revision quan sát: `bc9570b5d6ae5927b55aea76b77ae098d7b2b423`.
- **Chưa biết:** duration thực, nội dung bảng nhãn, độ đầy đủ transcript,
  timestamps, quyền sử dụng và đủ mẫu 5–10 phút hay không.
- Repo không có README tại URL kiểm tra; API trả `cardData=null`, không thấy
  license công bố trong card. Tên "long" và thư mục "2_speaker" không đủ
  chứng minh thời lượng hay tính chất hội thoại của từng file.

**Đề xuất:** chỉ đưa vào danh sách chờ. Liên hệ chủ dữ liệu/kiểm tra license và
schema nhãn trước; không tự tải audio hoặc dùng làm benchmark thương mại.

## 3. VietMed / VietMed-Sum — nếu production có hội thoại y tế

- ASR: <https://huggingface.co/datasets/leduckhai/VietMed>
- Hội thoại/summarization: <https://huggingface.co/datasets/leduckhai/VietMed-Sum>
- Tài liệu gốc: <https://github.com/leduckhai/MultiMed/tree/master/VietMed-Sum>
- VietMed card mô tả 16 giờ labeled, 1000 giờ medical unlabeled và 1200 giờ
  general unlabeled; có liên kết bộ đầy đủ do tác giả cung cấp. Schema HF ASR
  có `duration`, `seq_name`, `audio_name`, speaker và utterance ID.
- HF ASR đang đóng gói theo utterance: **không coi các hàng ngắn là recording
  dài**. Cần xác nhận có bản ghi gốc liên tục, timestamp/nhãn đầy đủ và quyền
  truy cập; chỉ nối utterance cùng recording khi có timeline gốc chính xác,
  không ghép mất khoảng nghỉ rồi gọi đó là long-form tự nhiên.
- Bản <https://huggingface.co/datasets/knguyennguyen/vietmed-sum> có schema
  `transcript`/`summary`, không có audio trong schema card đã xem. Không dùng
  riêng bản text này làm bộ ASR long-form, cũng không lấy summary làm reference.
- License card VietMed: MIT; bản knguyennguyen/vietmed-sum: Apache-2.0.
  Card leduckhai/VietMed-Sum đã đọc không công bố license rõ ràng. Cần kiểm tra
  riêng quyền recording y tế, dữ liệu nhạy cảm, nguồn file gốc và consent.

**Đề xuất:** ứng viên bổ sung theo domain, không phải nguồn đã xác nhận sẵn
10–20 file 5–10 phút có gold transcript. Bộ VietMed100 lịch sử của dự án chỉ là
clip ngắn và không thay thế được bộ long-form này.

## Bộ benchmark nên chọn khi có phê duyệt thu thập

Khuyến nghị **15 recording × 5–10 phút**, tổng khoảng 75–150 phút:

- Bắt đầu từ YODAS2 vi000 nếu đủ metadata và quyền sử dụng.
- Đa dạng giọng vùng miền, độc thoại/hội thoại, khoảng nghỉ, tiếng nền và tốc độ.
- Mỗi recording là một đơn vị split/bootstrap; không chia cùng video/kênh/người
  nói vào cả dev và test. Có thể dành 5 recording cho dev và 10 cho test.
- Chọn file theo metadata trước khi xem kết quả ASR, không chọn mẫu mà hệ mới
  thắng. Ghi cả clip loại bỏ và lý do.
- Reference do người nghe hiệu đính, đặc biệt từ phủ định, số, tên riêng, đoạn
  đầu/cuối và vùng VAD có thể bỏ sót. Không dùng PhoWhisper/GPT-2 tự tạo gold.
- Manifest sau này cần nguồn/revision, recording ID, quyền sử dụng, duration
  decode thực, offset nếu crop, SHA-256, reference và trạng thái human review.
- Không dùng FLEURS/Common Voice/VIVOS hay VietBud500 clip ngắn nối ngẫu nhiên
  làm bằng chứng chính cho chất lượng long-form.

Nếu yêu cầu là **có đủ file đúng 5–10 phút và transcript gold ngay lập tức**, các
metadata đã xem chưa đủ để cam kết. Bước tiếp theo cần được cho phép riêng là
kiểm tra metadata duration/reference rồi mới lập danh sách file cụ thể; không
có bước đó hay tải dataset trong thay đổi này.
