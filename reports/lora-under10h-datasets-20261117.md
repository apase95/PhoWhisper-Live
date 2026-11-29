# PhoWhisper-small LoRA dưới10giờ: ưu tiên nguồn dữ liệu — 2026-11-17

## Kết luận ngắn

Có thể **thử** LoRA nhỏ trên PhoWhisper-small với5–6giờ train sạch; không có bằng
chứng hiện tại bảo đảm tăng WER/CER hoặc fitGPU4GB. Số giờ nhỏ làm giảm tổng thời
gian train, **không tự giảm peakVRAM**. Chất lượng nhãn và domain match quan trọng
hơn việc dùng đủ9giờ dữ liệu bất kỳ.

- **ViMD** là ứng viên gần mục tiêu hội thoại/vùng miền nhất trong các nguồn đã
  kiểm tra, vì paper chọn phỏng vấn người dân, loại giọng phát thanh viên, có
  human correction/QC. Cần chấp nhận/làm rõ licenseNC-ND và audit subset trước.
- **VIVOS** là nguồn nền dễ đóng băng/tái lập nhất: official Zenodo DOI/version,
  checksum và archive~1,47GB; labels prompt rõ, speakerIDs. Nhưng speech đọc sạch,
  không thay thế dữ liệu hội thoại.
- **FLEURS vi_vn** có nguồn Google và CC BY4.0, train~9,08giờ theo metadata;
  phù hợp nguồn read-speech/control, không đủ sát social conversation để là ưu
  tiên duy nhất. Đừng train vào test đã dùng benchmark.
- Common Voice HF chính thức **đã chuyển nơi phân phối**; Bud500/viVoice/VSV có
  access/annotation/provenance caveats. Không coi mọi repo Hub là nguồn gold ổn định.

**Chưa train, chưa tải audio hoặc weights, chưa thêm PEFT vào runtime.** Chỉ tải
cards/metadata/transcript TSV/prompt text, paperPDF và code/docs để đọc, không chạy
loader từHub. HEAD requests chỉ lấy header. Không chấp nhận gated terms thay user.

## 1. So sánh nguồn

### ViMD — gần domain hiện tại nhất, ưu tiên sau bước audit/quyền

Nguồn tác giả:[nguyendv02/ViMD_Dataset](https://huggingface.co/datasets/nguyendv02/ViMD_Dataset),
revision`3a5b30157034e7eadd5c75fae1a820c6f9383398`.
[Paper EMNLP2024](https://aclanthology.org/2024.emnlp-main.426/) đã đọc phần4.1/QC
và limitations, không chỉ dựa mô tả ngắn trên card.

Bằng chứng tác giả mô tả:
-102,56giờ/18.949utterances/63tỉnh; train81,43h, valid10,26h, test10,87h.
- Nguồn từ chương trình truyền hình địa phương nhưng **chọn phỏng vấn cư dân và
  loại giọng người dẫn tin**. Không đồng nhất nguồn"bản tin"với read-speech.
- AssemblyAI tạo nhãn ban đầu, GroupA hiệu đính theo vùng giọng. GroupB chép độc
  lập20%samples, nếu inter-annotator WER không dưới8%thì phải làm lại phần dialect.
  Đây là quy trình QC được tác giả báo cáo, không bảo đảm mọi clip là gold hoàn hảo.
- Card có speakerID/province/region/gender/length; paper nói speaker-exclusive
  train/valid/test. Giữ official splits, kiểm tra lại grouping khi xuất manifest.
- Paper thừa nhận còn lỗi phiên âm vùng miền và lệch giới tính (~3nam/1nữ).

**Tính ổn định/tải:** Hub hiện không gated; first train parquet shard HEAD200,
407.660.709bytes. Train có103shards. Chưa tải shard/audio hoặc verify checksum
payload. Rows endpoint train trả500trong lượt này; statistics vẫn trả kết quả
**partial**,1560rows đầu chỉ gồmNorth/7tỉnh. Không suy đây là thống kê toàntrain,
và **không dùng take(N)/firstshards để mặc định lấy vài giờ "đa vùng"**. Cần lựa
chọn theo metadata/quota tỉnh-vùng-speaker và sumduration thực sau tải.

**License card: CC BY-NC-ND4.0**, research dataset. Đọc điều khoản trước training;
xin làm rõ quyền chuyển đổi/phân phối subset/adapter/merged model nếu cần public
hoặc commercial. Không diễn giải ND là tự động được phát hành weights đã học;
đây không phải tư vấn pháp lý. Không khẳng định repo công khai cho phép mọi usecase.

**Đề xuất:** sau khi xác minh điều khoản và audit15–20phút audio ngẫu nhiên, lấy
khoảng4giờ từ official train, cân bằng3vùng hoặc trọng số mục tiêu được định nghĩa
trước. Ưu tiên utterances ngắn có nhãn phủ đủ, không chỉ những sample model đoán dễ.

### VIVOS — nền sạch, nguồn lưu trữ rõ; không đủ domain hội thoại

Nguồn chính:[Zenodo7068130](https://doi.org/10.5281/zenodo.7068130), version1.0;
metadata nói đây là official replacement của websiteAILAB cũ. HF tác giả:
[AILAB-VNUHCM/vivos](https://huggingface.co/datasets/AILAB-VNUHCM/vivos),
revision`3cbfb2502e5e84776b4b778b020a09759f723f52`.

- Theo nguồn:15giờ read-speech, thu microphone tốt trong môi trường yên tĩnh.
- Train14h55m:11.660utterances/46speakers; test45m:760utterances/19speakers.
- Đã đọc prompt text gzip (không audio), kiểm tra đúng11660/760lines,
  46/19speakerIDs và **không trùng speakerID giữa official splits**.
- Zenodo archive`vivos.tar.gz`:1.474.408.300bytes, declared
  MD5`72972a8b14050f3f11ea7c3debabd7af`. HEAD của HF archive200và cùng size;
  chưa tải payload để so checksum. Đọc prompt không chứng minh người nói không
  đọc lệch câu: cần nghe audit trước khi gọi là gold training subset.
- **License CC BY-NC-SA4.0/academic** được cảZenodo và HF nêu. Không phảiCC0;
  không lấy nhãnApache của loaderPython làm licenseaudio.

Nguồn tốt để làm1–2giờ replay/control, hoặc smokeLoRA khi cần nhãn rõ. Không kỳ
vọng chỉ trainVIVOS giải quyết giọng nói nhanh/hội thoại07/10. PhoWhisper đã được
đánh giá trênVIVOS theo repo chính thức; chưa xác minh đầy đủ overlap upstream
training nên không quảng cáo corpus này là dữ liệu hoàn toàn mới với base model.

Archive gốc lớn hơn10giờ không vi phạm budgetfine-tuning nếu chỉ xuất subset
train nhỏ hơn10giờ; nhưng phải tính disk/network của archive riêng. Dùng DOI
version hoặc pinnedHF artifacts, cache offline; đừng chạy legacy loadercode khi
chưa kiểm tra tương thích Datasets3/4.

### FLEURS Vietnamese — nguồn rõ, license thoáng hơn, vẫn là đọc câu

Nguồn:[google/fleurs](https://huggingface.co/datasets/google/fleurs), config`vi_vn`,
revision`70bb2e84b976b7e960aa89f1c648e09c59f894dd`, licenseCC BY4.0.

Đã đọc toàn bộ ba TSV tiếng Việt và cộng declared num_samples/16000, **chưa đo
WAV thực tế**:

| Split | Rows | Giờ theo metadata | Giờ từ clip3–15s |
|---|---:|---:|---:|
|train|2994|9,0765|7,2101|
|dev/validation|361|1,1943|0,8253|
|test|857|3,0038|1,8627|

Mọi filename unique trong từngsplit; parser dùng literal tabs/QUOTE_NONE vì
transcript có literalquotes, không parse bằng defaultCSVquoting. Train có sample
đến42,18s, không tự truncate để vừaWhisper30s. Chọn clip phù hợp hoặc segment
chỉ khi có text alignment đúng.

- Card nói official train speakers khác dev/test. Dùng official splits; không
  shuffle toàn bộ rồi chia vì một câu có thể có nhiều bản đọc.
- Train tiếng Việt raw archive HEAD200,1.607.278.457bytes. Có parquet-data theo
  từngngônngữ/split. Không tải toàn bộ102ngônngữ/350GB.
- Toàn bộtrain+dev+test>10giờ: phải lấy subset nếu budgettổng<10, không gọi cả
  FLEURS Vietnamese là bộ dưới10giờ chỉ vì train<10.
- Read-speech từ câuFLoRes; nguồn/licensing rõ nhưng domain mismatch với đời sống.
  Dùng1giờ làm nguồn phụ/control, không mặc định là corpus thích hợp nhất cho07.
- Repo hiện có rawTSV/audioarchives/parquet; URL`fleurs.py`đã404. Không sao chép
  lệnh legacyload_dataset/script cũ rồi hứa chạy với Datasets4; dùng pinned data
  artifacts và manifest được kiểm tra.

### Common Voice — hữu ích nhưng không còn đường HF cũ ổn định

[Repo Mozilla chính thức](https://huggingface.co/datasets/mozilla-foundation/common_voice_17_0),
revision`11dc88355e899d1bf2df74f01b904a8544a17b33`, hiện chỉ có notice:
**từ10/2025, phân phối exclusively qua[Mozilla Data Collective](https://datacollective.mozillafoundation.org)**.
Không đề xuất lại loaderHF chính thức cũ như một đường download sẵn dùng.

Có mirror`fsicoli/common_voice_17_0`cardCC0, nhưng mirror/accessibility không tự
thay thế điều khoản/phân phối của nguồn chính thức. Cần user lấy releasevi phù hợp,
xác nhận quyền, pinversion và chỉ chọn validated clips/giữclientIDđểgroup. Chưa
xác nhận download workflow authenticated hiện tại; FAQ chính thức trả403ở lần
khảo sát này, không kết luận cảMDC không dùng được. Không nhận làm nguồn#1
"ổn định sẵn"khi chưa qua bước này.

### VietMed — có supervised train nhỏ, nhưng lệch domain

[leduckhai/VietMed](https://huggingface.co/datasets/leduckhai/VietMed),
revision`f302146de79c5cbd6a7d14400fefa2c8cfda7738`, cardMIT.

- Card16giờ labeled; statistics train **không partial**:2773rows,mean6,23008s,
  tương đương~4,799h theo rounded metadata. Train13speakerIDs,5audio recordings,
  chủ yếuDoctor; Consultation/Tel. Không tự coi2773rows là2773recording độc lập.
- Card ghi đã sửa audio-transcript mismatch tháng10/2026. Pinrevision mới; không
  trộn bản sửa với hashes/labels cũ. Đã đọc2metadata rows, không fetchaudioURLs.
- Phù hợp nếu ứng dụng medical, không phải dữ liệu nền tốt nhất cho hội thoại
  gym/nội thất/tiểu phẩm. Phải loại overlap với mọiVietMed benchmark đã dùng trong
  dự án; chỉtrain officialtrain, giữdev/test ngoài training.

## 2. Các nguồn không chọn làm gold chính ngay

- **Bud500**:`linhtran92/viet_bud500`, revision
  `4b30571f395781fddc3a4946fb378648f8572714`, hiện gatedauto. Domainpodcast/travel/
  food có vẻ phù hợp, nhưng cardkhông làm rõ mức humanverification; frontmatter
  CC BY-NC-SA4.0 trong khi phầnLicense ghiApache2.0 và có copyrightdisclaimer.
  Cần hỏi tác giả/kiểm tra quyền+nhãn trước, không tự chọn điều khoản dễ nhất.
- **viVoice**:`capleaf/viVoice`, gatedauto, CC BY-NC-SA4.0/research, card yêu cầu
  institutional email. Mục tiêuTTS, không tự coi transcript là ASRverbatimgold.
  Cardước lượng1,8%lỗi chỉ tính sai sốlượngtừ, loại trừ sai từ gầnâm/punctuation,
  chính là nhóm có thể quan trọng cho dự án. Không gọi1,8%làWER hay gold guarantee.
- **VSV1100**:`NhutP/VSV-1100`, gatedauto, cardApache2.0. Socialspeech gần domain
  nhưng cardđã đọc chưa làm rõ humanannotation/QC; schemaaudio/transcription thiếu
  speaker/recordingIDs. Giữ làm ứng viên sau khi có provenance/QC, không mặc định
  tốt chỉ vì1100giờ hoặc licensefrontmatter.
- **GigaSpeech2 train**: tựđộngtranscribe/pseudo-refine, không phải gold chủ đạo
  cho budgetítgiờ. Dev/test có humanannotation theo card nhưng không lấy chúng
  làmtrain rồi dùng lại benchmark. CardApache2.0 không thay điều khoản access
  non-commercial research/education; repo gatedauto.
- **tsdocode/vi_speech_ytb_small và các caption/pseudo-labelYT**: chỉ dùng các đoạn
  đã nghe sửa và có quyền; không tự coi nguyênnhãn tải về là sạch.10file đã dùng
  quá nhiều lần làmdev/diagnostic: giữ nguyên đểso sánh lịch sử, khôngtrain rồi
  báo lại chúng như unseen test.

## 3. Bộ dưới10giờ cụ thể đề xuất

Đây là **kế hoạch giờ mục tiêu, chưa phải subset đã tải/chọn/kiểm duyệt**. Dành
cho nghiên cứu sau khi đã kiểm tra license; không mặc định dùngcommercial.

| Vai trò | Nguồn | Giờ mục tiêu |
|---|---|---:|
|Train chính|ViMD officialtrain, cânvùng/ngườinói|4,00|
|Train replay|VIVOS train, speakerIDs không nằmcontrol-dev|1,00|
|Train khớpứng dụng|Recording mới có quyền, được sửa verbatim, không thuộc10file|0,50|
|Dev target|ViMD officialvalid|0,50|
|Dev giữ chấtlượngchung|VIVOS train speakers riêng, loại toàn bộspeaker đó khỏitrainpool|0,25|
|Test mới|ViMD officialtest|0,50|
|Test khớpứng dụng|Recording mới khác session/video/speaker so với train|0,25|
|**Tổng mới**||**7,00**|

Cộng10file diagnostic hiện có~0,99h vẫn~8h tổng annotated data. Training thực5,5h,
không phải7h. Dev/test không bao giờ làmtrain. Các mốc giờ có thể lệch nhẹ để
không cắt giữa từ/câu hoặc phá groupdisjointness.

Nếu không thể tự sửa45phút target mới, có thể pilotchỉViMD+VIVOS trước, nhưng
không hứa cải thiện thuật ngữ/code-switching riêng. Nếu không chấp nhận license
ViMD/VIVOS, thay bằngFLEURStrain+audio tựthu có consent/quyền phù hợp; đổi lại
cần nhiều dữ liệu in-domain hơn, không coiFLEURS là hội thoại tựnhiên.

### Quy trình tuyển dữ liệu quan trọng hơn thêm giờ

1. Audit15–20phút mỗi nguồn trước khi lấy4giờ; nghe random theo vùng/điều kiện,
   không chỉ đoạn model đoán đúng. Nếu nhãn lỗi có hệ thống, dừng nguồn đó.
2. Chốt quy ước số/tên/tiếngAnh/tiếngđệm/lặp trước khi train; giữ dấu tiếng Việt,
   không rút gọn paraphrase câu nói, không để ASR tự"sửa gold". Tiếngkhông nghe
   rõ thì loại/đánh dấu review, không đoán một transcript đẹp.
3. Group theo speaker/session/video trước khi chọnclip. Giữofficialsplits;
   fileSHA không phát hiện các crop/encode khác nhau của cùngrecording.
4. Tính duration bằng audio đã decode, resample rõ vềmono16kHz, ghi original+
   processed hashes. NguồnViMD giữ sample rates gốc; card30s không có nghĩa mọi
   file<=30(thống kêpartial có30,85s). Không silentlytrim audio/text.
5. Không lấy phầnđầu dataset. SnapshotstatViMDpartial đầu1560rows đềuNorth;
   samplingphải có quota3vùng/province/speaker/gender theo mục tiêu, không chỉseed.
6. Manifest ghi source/revision/license/originalsplit/recording/speaker/duration/
   transcriptSHA/audioSHA. Cache subsetđược duyệt offline để nguồnmain thay đổi
   hoặc ngừnghost không làm đổi experiment. HEAD200không bảo đảm mãi mãi online.

## 4. LoRA nhỏ phù hợp với4GB — kế hoạch, chưa implementation

Giữ **PhoWhisper-small**. Train bằng approvedHF snapshot offline, không train
trực tiếp CT2 binary. Native inference vẫn có thể tắt hoàn toàn.

### Preset đầu tiên

| Thành phần | Đề xuất |
|---|---|
|Weights nền|officialPhoWhisper-small cùngrevision/artifact đang dùng|
|Freeze|toànencoder và baseweights|
|LoRA target|chỉ q_proj/v_proj của decoder self-attention + cross-attention|
|Rank/alpha/dropout|r4/alpha8/dropout0,05; biasnone|
|Trainables ước lượng|~294.912params nếu48linear768×768 khớp, cần xác nhận names/count thực|
|Batch|1, accumulation8|
|Precision|FP16, compatibleSDPA; không bắt đầu bằngbitsandbytes nếu chưa cần|
|Memory|gradientcheckpointing, use_cacheFalse khi train|
|Learning rate banđầu|5e-5, không grid lớn trên vài giờ|
|Run đầu|smoke1batch+10–20steps, sau đópilot1epoch, chỉ tăng tới2–3epochs nếu dev ủnghộ|
|Chọncheckpoint|devWER/CER trêndecode protocolcốđịnh + kiểm tra generaldev; không test-guided tuning|

**Đừng dùng mỗi`target_modules=['q_proj','v_proj']`rồi tưởng đã freezeencoder**:
suffixmatch này có thể gắnLoRA vào cảencoder. Cần lọc tên decoder vàassert trainable
names; count~0,295M chỉ là công thức dự kiến, không phải measurement trong task này.

Nếu quáVRAM/overfit, thửLoRA chỉ4decoderlayers cuối (~98.304params theo cùng
côngthức) thay vì giả định giảmr tự khắc hếtOOM. Nếu cần học âmhọc/vùnggiọng nhiều
hơn, freezeencoder hoàn toàn có giới hạn; chỉ cân nhắc LoRAencodercuối sau khi có
bằng chứng vàmemorybudget, không thêmngaymọinơi.

### Những điểm dễ gây hiểu nhầm

- LoRA giảmgradient/optimizerstates, không xóa activations/CUDAworkspace.244M
  baseparamsFP16~488MBkhông chứng minhtrainfit4GB. Dừng inferenceGradioGPU trước
  train, đo peakallocated/reserved vàprocessVRAM, đểheadroom.
- Clip ngắn giảmdecoderlabel lengths; Whisperfeatureextractor thường padencoder
  tới30s. **Không hứa audio5s giảmencoderVRAM6lần.**
- Checkpointing với frozeninputs có thể làm mấtgradient nếu cấu hình sai. Thử
  non-reentrantcheckpointing khi phù hợp, kiểm tra lossfinite, LoRA có gradient/
  update và encoderkhôngtrain. Một sốLoRAAgradbanđầu0doBkhởi tạo0là bìnhthường;
  không yêu cầu mọiadaptergradnonzero ngaybackwardđầutiên.
- QLoRA4/8bit là fallback sau memorysmoke, không default. Bitsandbytes/CUDA/
  versioncompatibility cần kiểm tra riêng; không copy quantizationhelper vào
  modelFP16 một cách mùquáng. CurrentoverlayPython3.14 không phải trainingenv đã
  xác minh; dùngenvriêng3.11/3.12với dependencies được pin sau smoke.
- Không thêmtokens chỉ để họcgym/logo; tokenizerWhisper đã có thể biểu diễn tiếng
  Anh. Thêmvocab tùyý còn phásmallconversionguard. Cần nhãn đúng/cùngstyle và
  audio thực tế, không wordlist thay data.
- Không bậtcontroller/hotwords/beam5trong lầnđánhgiá LoRAđầu: chỉ đổiweights,
  giữCT2VAD/chunkedbeam1 để phân biệt gain từ training.

### Các phương án nhẹ bổ sung, không thay model chính

- **LoRA4decoderlayers cuối** là ablation nhỏ hơn preset12layers, vẫn cần nhãn
  và đo WER; không mặc định ít tham số hơn sẽ tốt hơn hoặc tiết kiệm đủVRAM.
- **Chỉ học LayerNorm/bias có sẵn ởdecoder** có thể làm đối chứng rất nhỏ nếu
  triển khaiLoRA khó. Không thêmAdd&Norm mới ngẫu nhiên. Capacity thấp, chưa có
  bằng chứng sẽ sửa được các lỗi từ/âm học hiện tại; activation memory vẫn phải đo.
- **Augmentation nhẹ chỉ ởtrain** (SpecAugment hoặc thay đổi tốc độ nhỏ, không
  đổi pitch) giúp khảo sátrobustness với dữ liệuít. Không sửadev/test, không coi
  bảnaugment là recording độc lập hoặc làm sốgiờgold tăng. Thửtừngbiến sau khi
  baselineLoRAchạyổn, tránh gridlớn/tune trên10sample cũ.

### Đưa vềCT2

Sau train, giữadapter+baseprovenance, merge vào bảnHF dense riêng trênCPU,
savecheckpoint/tokenizer, convertCT2bằngconverterhiện có, kiểm tra parity và WER
thực. MergeLoRA tuyến tính không thêmlayer tại inference nên vẫn có cơ hội dùng
runtimeCT2Whisper-small, nhưng export/precisionparity phải đo, không bảo đảm
bitexact hoặc scorekhông đổi. Không ghi đè baselineapprovedmodel; chỉpromote sau
khi dev/control/testcủa runđãchốt đạt tiêu chí.

Trainer hiện tại`training/local/train.py`là **fullfine-tune FP32**, chưa có PEFT/
LoRA/AMP/checkpointing pathnày. Không chạy commandcũ rồi nghĩ đó làLoRA. Task hiện
tại chỉ là khảo sát/đềxuất; chưa sửatrainer hoặc chọnmodelmới.

NguồnPEFT: [LoRA docs](https://huggingface.co/docs/peft/package_reference/lora),
[WhisperASRguide](https://huggingface.co/docs/peft/main/en/task_guides/int8-asr),
[WhisperLoRAexample v0.17.1](https://github.com/huggingface/peft/blob/v0.17.1/examples/int8_training/peft_bnb_whisper_large_v2_training.ipynb).
Examplechính thức dùnglarge/8bitkhông chứng minhsmallFP16fit4GB; cấu hình đề xuất
r4/decoderonly là thí nghiệm cần verify, không phải kếtquảđãtrain.

## 5. Thử nghiệm nhỏ nhất nên làm tiếp

1. Chốt mục tiêu research/commercial vàquyền trước. Nếu research: auditViMD+VIVOS,
   xuấtpilot0,5–1giờtrain+devspeaker-disjoint; không gom đủ7giờ ngay.
2. SmokeLoRA50–100optimizersteps, kiểmtraVRAM/gradient/finite loss vàschemaexport.
3. Nếu chạyổn, mới tạo subset7giờnhư bảng; base vsLoRAđánh giá cùngdecodeCT2.
4. Báo WER/CER/S-D-I theo domain/region vàgeneralcontrol. Không chỉtrainloss,
   spellingEnglish hay mộtfiletốt lên; không hứa %gain trước kếtquảthật.

## Nguồn và khả năng tái lập

Snapshots tại`outputs/research/lora-under10h-20261117/`:HFcards/metadata/revisions,
ZenodoJSON/declaredchecksum,VIVOSprompts,FLEURSTSV+duration summary, ViMDpaper+
textmethodsexcerpt, PEFTexample/docs, HEAD-onlyavailabilitylogs vàHTTPerrors.
FLEURShours là tổngdeclarednum_samples, chưa audioaudit. ViMDstats làpartial,
không dùng suy toàncorpus. VIVOSspeakerIDcheck chỉ là metadataIDs, không re-identify
ngườinói hoặc khẳng địnhkiểmchứnggiọng thật. FAQCommonVoice/PhoWhisperpaperURL
trả403, không bypass/auth hoặc giả là đãđọc. Nguồncardhiện có không đủ để loại
trừ upstreamtrainingoverlap trên mọicorpus public.

Giấyphép nêu theo nguồn tại revisionđãpin, không phải tư vấn pháp lý. "Tốt và ổn
định"ở đây nghĩa là có nguồn/version/QC mô tả và đườnglấydata cóthể kiểmtra;
**chưa có bộaudiođượcnghekiểmduyệt hay subsetfine-tuning sẵn trong task này**.

Metadata audit đạt: FLEURSTSV counts khớp card, filename unique/num_samples>0;
VIVOSprompt counts/IDs/speaker disjointness; phép cộng budget5,5htrain/7htổng.
Lưu `metadata-audit.json` và SHA256manifest các nguồn đã đọc. `git diff --check`
đạt. Không chạy tests model/trainer vì không sửa runtime/training code và chưa
train/benchmark LoRA; metadata audit không thay cho nghe kiểm nhãn hoặc memorysmoke.
