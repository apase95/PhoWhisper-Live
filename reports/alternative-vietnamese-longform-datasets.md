# Nguồn thay thế cho benchmark ASR tiếng Việt long-form

## Phạm vi và kết luận

Tìm qua Hugging Face Hub API, Kaggle API, LDC, GitHub SpeechColab và Zenodo;
đọc card/schema, file inventories, statistics, metadata rows và transcript text.
Không tải audio/archive có audio, không chạy model/benchmark, không đăng ký hay
chấp nhận điều khoản thay người dùng. Một CSV transcript/manifest nhỏ từ Kaggle
được đọc; không tải dataset audio tương ứng.

Mục tiêu: 10–20 recording tiếng Việt liên tục 300–600 giây, chủ đề xã hội/đời
sống, có full transcript dùng được làm reference. **Chưa xác nhận được một bộ
miễn phí đáp ứng tất cả điều kiện, đặc biệt gold quality và nguồn recording.**
Có một ứng viên miễn phí mới đã xác nhận được nhiều hàng đúng thời lượng và
có transcript: `tsdocode/vi_speech_ytb_small`. LDC và các nguồn licensed có
annotation rõ hơn nhưng không phải bộ free download và cần xác minh duration.

## 1. tsdocode/vi_speech_ytb_small — ưu tiên kiểm tra trong nhóm miễn phí

- [Dataset](https://huggingface.co/datasets/tsdocode/vi_speech_ytb_small)
- Revision: `789375b8abaedc94da243e63c677553dcdab74bd`.
- Card khai báo98.431 hàng, ~700 giờ, `audio`, `transcription`, `duration`,
  ngôn ngữvi, licenseMIT. Không thấy phương pháp tạo/kiểm duyệt transcript trong
  card. MIT trên card không thay thế xác minh quyền recording YouTube gốc.
- Statistics endpoint là **partial** (3.663 hàng), có duration tới765,6 s:
  không dùng max/mean này làm thống kê toàn bộ98.431 hàng.
- Filter endpoint bịHTTP500 (Hub authentication check timeout), không phải
  bằng chứng bị từ chối quyền. Đã chuyển sang đọc metadata `/rows` có giới hạn.
- Đọc thành công4.000 hàng metadata trong vùng offset0–4.999 (50 request100
  hàng;10 request lỗi502/timeout không được tính là đã đọc). Tổng JSON trả về
  thành công4.721.593 bytes; **không fetch audio URLs có trong response**.
- Tìm thấy22 hàng duration300–600 s, có transcript không bị viewer truncation.
  Đây không phải22 recording độc lập/domain-social/gold đã xác nhận.
- Đọc lại6 hàng ví dụ cho thấy revision trong cached-assets URL trùng revision
  trên. Index chỉ có ý nghĩa khi pin đúng revision; không dùng index trên main
  có thể thay đổi.

Các hàng đúng thời lượng tìm được:

| Row index (`train`) | Duration s |
|---:|---:|
| 940 | 319,68 |
| 1108 | 577,92 |
| 1109 | 396,48 |
| 1110 | 498,96 |
| 1344 | 325,92 |
| 1626 | 347,36 |
| 1686 | 408,16 |
| 2665 | 332,00 |
| 2968 | 349,68 |
| 3570 | 365,20 |
| 3611 | 301,60 |
| 3743 | 347,20 |
| 4003 | 374,64 |
| 4036 | 311,84 |
| 4084 | 370,96 |
| 4146 | 300,80 |
| 4181 | 359,44 |
| 4220 | 541,36 |
| 4223 | 300,96 |
| 4231 | 327,76 |
| 4279 | 482,24 |
| 4382 | 341,28 |

Quan sát từ text, chưa nghe audio:

-2665: hỏi–đáp về người neo đơn/hoạt động hỗ trợ tại cơ sở tôn giáo.
-3611: nói về lắp đặt/trải nghiệmTV.
-4036,4220,4223: trao đổi/bài giảng tài chính–đầu tư.
-4181: chuyển đổi số trong môi giới bất động sản.
-4382: tư vấn nguồn gốc/chất lượng máy tính mua lại.

Không lấy hết22 hàng làm bộ social: nhiều mẫu là soi kèo/quảng cáo cờ bạc,
đọc kinh, tóm tắt phim hoặc có text khó hiểu. Việc có nhiều text hơn YODAS2
không chứng minh text đúng, liên tục hay độc lập. Có dấu hiệu cần hiệu đính
trong những đoạn đã đọc; **không chấm WER trực tiếp như gold**. Card/schema chưa
cung cấp source video/channel/speaker IDs để chứng minh provenance/disjointness.

**Đề xuất:** đây là nguồn miễn phí mới đáng ưu tiên sàng lọc metadata; sau đó
nghe/hiệu đính15 mẫu và kiểm tra quyền, không promote nguyên dataset thành test.

## 2. IARPA Babel Vietnamese — LDC2017S01

- [Catalog chính thức](https://catalog.ldc.upenn.edu/LDC2017S01)
- [Tài liệu ngôn ngữ/phiên âm](https://catalog.ldc.upenn.edu/docs/LDC2017S01/)
- [Transcript sample công khai](https://catalog.ldc.upenn.edu/desc/addenda/LDC2017S01.txt)

Catalog: khoảng201 giờ thoại điện thoại tiếng Việt, gồm conversational **và
scripted**, thu năm2012 bởi Appen; có transcripts UTF-8, nhiều vùng giọng,
độ tuổi16–64, nhiều điều kiện môi trường. Audio8 kHz,8-bit a-law, định dạngSPHERE.
Đã đọc transcript sample và tài liệu mô tả chuẩn phiên âm, không tải audio sample.

- Ưu điểm: nguồn nghiên cứu có quy trình phiên âm, phù hợp kiểm tra hội thoại
  tự nhiên hơn caption YouTube không kiểm duyệt. Phải chọn phần conversational,
  không lấy scripted làm đại diện toàn bộ lời nói đời thường.
- Chưa xác nhận danh sách10–20 calls dài300–600 s từ metadata công khai. Catalog
  không liệt kê duration từng file. Cần hỏi LDC/inventory được cấp quyền, hoặc
  chọn cửa sổ liên tục5–10 phút từ call đủ dài cùng nhãn phủ đủ.
- Có license riêng/fee theo loại tổ chức; không phải CC/open download.8 kHz
  telephone là channel khác podcast/video wideband; không dùng làm bằng chứng
  duy nhất cho production social podcast. Resample không phục hồi băng tần mất.

**Đề xuất:** ưu tiên hỏi nếu cần reference có quy trình rõ ràng và có ngân sách;
không khẳng định đã có20 file đúng thời lượng sẵn tải miễn phí.

## 3. SpeechData.ai Vietnamese Conversational — nguồn thương mại

- [HF card](https://huggingface.co/datasets/SpeechDataAI/vietnamese-conversational-speech)
- [Trang nhà cung cấp](https://www.speechdata.ai/datasets/vietnamese)

Card **nhà cung cấp tự công bố**:2.000 giờ,200 native speakers, thoại tự nhiên
hai người, dual-channel, transcript time-aligned/human-verified và consent cho
commercial use. HF repo chỉ là dataset card; audio không host ở đó. Sample và
quote được gửi khi liên hệ.

Không được xem các tuyên bố này là quality đã được mình audit. Chưa nhận sample,
chưa biết duration từng cuộc gọi hoặc số lượng được phép xin. Request cần ghi rõ
15–20 recording/crop liên tục300–600 s, chủ đề đời sống, full verbatim transcript,
người kiểm nhãn, vùng giọng, cách ghép hai kênh, consent và quyền commercial eval.

**Đề xuất:** đường chọn đúng specification nếu có ngân sách, không phải dataset
free đã xác nhận đáp ứng yêu cầu.

## 4. Kaggle Youtube-Podcast-Vietnamese-50h

- [Dataset](https://www.kaggle.com/datasets/tuandaodev/youtube-podcast-vietnamese-50h)

File inventory có nhóm`giangoi`, metadata CSV và `txts/podcast-N.txt`. Đã đọc
`giangoi/metadata.csv`3.256.736 bytes: manifest **không header, phân cách`|`**, gồm
12.859 tên WAV duy nhất,3 trường: filename/text có dấu/text không dấu. Median
text27 whitespace words; không có duration, timestamp hay original-video ID
trong manifest này. Không parse như CSV có header dấu phẩy.

Có nội dung vlog/đời sống và text đi kèm, nhưng **chưa xác nhận đủ recording
5–10 phút**. Không dùng chỉ số`podcast-N` để tự suy ra timeline hay nối ngẫu nhiên
clip thành benchmark tự nhiên. Chưa xác minh nhãn do người hay máy tạo. Kaggle
hiển thịCC0 nhưng cần đối chiếu quyền video gốc, không mặc định mọi audio đã được
chủ thể quyền cấpCC0.

**Đề xuất:** nguồn dự phòng về domain/short clips; chưa xếp trên nguồn#1 cho
long-form vì thiếu duration và mapping timeline.

## 5. Kaggle Vietnamese podcasts — không đạt độ dài

- [Dataset](https://www.kaggle.com/datasets/thinh127/vietnamese-podcasts)

Description:13.400 records, chủ đề self-development/soft skills,2 speakers,
clip1,42–29,4 s. File inventory xác nhận đường dẫn`chunks_audio/.../chunk_N.wav`.
Tên dataset có chữpodcast không có nghĩa audio nguyên tập. Card cũng có thống
kê giờ/mean không khớp hoàn toàn; không coi là nguồn10–20 recording5–10 phút.
License hiển thịUnknown.

## 6. Các nguồn khác đã kiểm tra và lý do không ưu tiên

- [DataHive Vietnamese conversations](https://huggingface.co/datasets/datahiveai/vietnamese-conversations-sample):
  card công bố8 conversations,12p44–51p04, CC-BY-4.0, natural unscripted; **không
  kèm transcript**, và chỉ8 cuộc thoại. Có thể hỏi custom collection, không phải
  bộ10–20 sample có nhãn sẵn.
- [GigaSpeech2 TEST chính thức](https://huggingface.co/datasets/speechcolab/gigaspeech2-test):
  card mô tả professional human annotations,11 giờVietnamese; TSV công khai có
 4.422 segments. Đã đọc TSV và hai metadata examples từAudioLLMs mirror, duration
  khoảng7,85/13,76 s. Đóng gói theo segment, chưa có mapping bảo đảm phục hồi
 20 recording liên tục5–10 phút. Có điều khoản non-commercial research riêng,
  không chỉ nhìn nhãnApache trên card. Hợp làm benchmark clip ngắn phụ trợ.
- [ViMD bản tác giả](https://huggingface.co/datasets/nguyendv02/ViMD_Dataset):
  nguồn tin tức63 tỉnh,102,56 giờ/18.949 utterances theo card. Statistics test
  hiện làpartial1.550 hàng với audio2,54–32,03 s; không suy max này ra toàn corpus.
  Không đủ bằng chứng có20 recording5–10 phút. Kaggle mirror mô tả nhầm như
  medical dialogue và gắn license khác bản tác giả: ưu tiên provenance gốc.
- [DataStudio testing200](https://huggingface.co/datasets/DataStudio/Vietnamese_ASR_TestingData):
  full statistics200 samples cho max54 s. BảnOld100 cũng max54 s. Có online
  meeting labels nhưng không đạt long-form.
- [shunyalabs Vietnamese](https://huggingface.co/datasets/shunyalabs/vietnamese-speech-dataset):
  test857 samples, full statistics max38,1 s; không phù hợp yêu cầu dài hiện tại.
- [VietSuperSpeech](https://huggingface.co/datasets/thanhnew2001/VietSuperSpeech):
  card average~12 s,32.267 samples; nhãn từZipformer, không phải long-form gold.
- [YouTube audio/Gemini labels](https://huggingface.co/datasets/nmcuong/vietnamese-youtube-audio-transcribed-gemini-2.5-flash):
  có nguồn social/podcast (Spiderum,Web5ngay,... trong inventory), nhưng chỉ một
  phần audio có transcript, nhãnGemini tự động, điều kiện non-commercial và yêu
  cầu quyền nguồn. Chưa audit duration/paired metadata; không gọi là gold ASR.
- [Kaggle Vietnam Travel transcripts](https://www.kaggle.com/datasets/huythoi/vietnam-travel-youtube-transcripts-and-ai-summaries):
  hơn500 vlogs theo card, nhưng inventory chỉ3 CSV (transcript/YouTubeID/title/
  summary), **không audio**. Cần quyền/lấy audio riêng; summary không phải gold.
- [Zenodo VIVOS](https://zenodo.org/records/7068130): nguồn nghiên cứu có transcript,
  nhưng đọc từng câu trong môi trường yên tĩnh, không phải conversation5–10 phút.
- [HF ASR leaderboard long-form](https://huggingface.co/datasets/hf-audio/asr-leaderboard-longform):
  Earnings21/22,TED-LIUM là **tiếng Anh**, không dùng thay bộ tiếng Việt.

## Khuyến nghị thực tế

1. Nếu ưu tiên miễn phí: tiếp tục sàng lọc nguồn#1, không tải hàng trămGB. Xin
   provenance/license clarification và chỉ nghe/hiệu đính những hàng đã chọn.
2. Nếu bắt buộc human-verified reference sẵn: hỏiLDC hoặc nhà cung cấp với đúng
   specification; chưa hứa đủ20 mẫu hay giá trước khi có inventory/quote.
3. Không ghép ngẫu nhiên utterance, không lấy pseudo-label làm gold, không coi
   vài đoạn metadata có vẻ hay là bằng chứng đủ20 sample social độc lập.
4. Bộ đề xuất15 recording×5–10 phút, nhiều người/nhiều nguồn; giữ một phầndev,
   phầntest không dùng tune. Nếu phảicrop, ghi recordingID và offset, lấy đầy đủ
   nhãn speech vùngcrop; không bỏ im lặng/chuyển lượt rồi gọi là bản gốc liên tục.
