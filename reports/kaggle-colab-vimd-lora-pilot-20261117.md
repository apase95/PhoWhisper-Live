# Pilot ViMD dưới1giờ, LoRA5epoch trênKaggle/ColabT4 — kế hoạch2026-11-17

## Khuyến nghị

**Chốt subset một lần, cache local, rồi train5epoch trên cùng subset.** Dùng
Hugging Face streaming ở bước tuyển dữ liệu nếu cần, không stream lại corpus
remote trong mỗi epoch của pilot nhỏ.

Task này là khảo sát/kế hoạch: **chưa tải audio/weights, chưa tạo KaggleDataset,
chưa upload notebook hoặc chạy training trên T4**. Mọi thời gian bên dưới là
công thức/dự toán, không phải benchmark. Trainer hiện tại của dự án vẫn là full
fine-tuneFP32, chưa có LoRA path để chỉ uploadrepo rồi chạy.

## 1. Pilot55phút, không phải train cả55phút

| Split | Lấy từ | Giờ/phút mục tiêu |
|---|---|---:|
|Train|ViMD officialtrain|40phút|
|Dev|ViMD officialvalid|7phút30giây|
|Test|ViMD officialtest|7phút30giây|
|**Tổng dữ liệu mới**||**55phút**|

- Cố gắng giữ3vùng Bắc/Trung/Nam và giới tính/người nói đa dạng, theo metadata;
  không lấy phần đầu/take(N)rồi gọi là subsetđại diện. Card+paper ViMD nói official
  splits speaker-exclusive; kiểm tra lạiIDs trong bộ xuất.
- Giữutterance nguyên vẹn và các nhãn đi kèm; không cắt audio chỉ để đủchínhxác
  40phút nếu chưa có wordalignment. Tính tổngduration đãdecode và đểdưới60phút.
- Ưu tiên clip khoảng8–20s nếu đủ quota; loại/ghi lại lỗi nhãn, clip>30s, file
  hỏng, speech bị cắt. Không sửa nhãn bằng chính model đang train.
- Chọn theo thời lượng, speaker vàvùng trước khi xem loss/WER. Metadata1550+
  rows đầu củaViMD đã thấy chỉNorth; shufflebuffer không thay kiểmtraquota.
- Nghe audit random10–15phút trước, nhất là đoạn giọng địa phương/tiếng nền.
- Chạy5epoch là pilot hợp lý, **không bảo đảm epoch5 tốt nhất**. Đo dev mỗi epoch,
  chọn checkpoint theo devWER đã chốt; test cuối một lần sau khi chọn. Dev/test
  chỉvài phút nên điểm còn nhiễu, không gọi là đánh giá production.
-10sample cũ giữ diagnostic ngoài train. Không dùng chúng để tinhchỉnh epoch rồi
  gọi kết quả cải thiện trên chính chúng là test độc lập.

NguồnViMD: [repo tác giả](https://huggingface.co/datasets/nguyendv02/ViMD_Dataset),
revision`3a5b30157034e7eadd5c75fae1a820c6f9383398`, CC BY-NC-ND4.0. Giữprivate
và xác nhận điều khoản cho xử lý/cloud training; private không tự thay quyền sử
 dụng/chuyểnđổi/phânphối. Không public subset/adapter/mergedweights trước khi rõquyền.

## 2. Streaming có lợi ở đâu?

### Streamingtoàncorpus trongtrain: không ưu tiên

- Parquet chứa audiobytes; chỉ muốn dùng55phút không có nghĩa network chỉ nhận
  đúng55phút. Đọc các rowgroups/shards không được chọn vẫn có thể tốn dữ liệu.
- ViMD train có103shards; một shard đã kiểmtraHEAD có407.660.709bytes(~408MB).
  Không hứa cần tải đúngmột shard để đủ3vùng và3officialsplits.
- Network/Hub lỗi hoặc thayđổi làm GPUđợi; decode/resample lặp5epoch vôích.
- IterableDataset thường không cólen; HFTrainer cầnmax_steps khi không biết độ
  dài. Việc chốt5epoch/resume/chọn đúngtậpcốđịnh phức tạp hơn Dataset hữu hạn.
- Streaming.shuffle dùngbuffer/shard order chứ không bảo đảm stratification.

### Quy trình tốt hơn

```text
HF pinned revision / selected parquet shards
              ↓
đọc metadata → quotas / speaker split / candidate IDs
              ↓
chỉ tải và decode candidates cần thiết (có thể dư theo rowgroup)
              ↓
mono16kHz PCM16 + text/manifest + actualduration/hashes
              ↓
đóng băng subset55phút → archive nhỏ
              ↓
copy về ổđĩa local củaVM → featurecache một lần → train5epoch
```

Nếu schema không có duration scalar thì cần đọc audio để đo; không tự suy từ
filebytes hoặc coi viewer audio stats là metadata đầy đủ từng sample. Sau khi
đãexportsubset, mọi epoch phải có cùngsampleIDs, không lấy55phút khác ở mỗi epoch.

Bướcprepare có thể chạyCPU/localhoặcnotebookCPU để không tốn quotaGPU. Phải
lưu filelist/revision/SHA và license. Curation không phụ thuộc Datasetviewer:
rows endpointViMD từng trả500, nhưng pinnedParquetHEAD vẫn200. Cần xử lý lỗi,
cache, không coi streaming là đảm bảo ổnđịnh hay randomaccess.

## 3. Dung lượng

Tính cho **mono16kHz PCM16**, decimalMB, không phải fileaudioViMD gốc:

`bytes = seconds ×16000samples/s ×2bytes/sample`.

| Thành phần | Dự kiến/tính toán |
|---|---:|
|Train40phút PCM16|76,8MB|
|Dev7,5phút|14,4MB|
|Test7,5phút|14,4MB|
|**Toàn bộ55phút PCM16**|**105,6MB** + WAVheaders/manifest|
|1giờ PCM16 nếu chọn đủ|115,2MB|
|WhispermelFP32 pad30s|80×3000×4=0,96MB/clip|
|Melcache200–400clips|192–384MB, chưa tính Arrow/cacheoverhead|
|HFsmallbase244M|~0,5GB nếuFP16 hoặc~1GB nếuFP32, không phải LoRAadapter|
|Decoder-onlyLoRAr4~0,295M|~0,6–1,2MB rawweights tùy dtype, thêm config/header|
|MergedHFsmall|~0,5–1GB riêng, không save mỗi epoch|

ArchiveFLAC/zip có thể nhỏ hơn tùysignal; chưa nén/đo subset nên không hứa con số.
Audio nguồn có thể nhiều sample rates/channels/encoding khác; dung lượng gốc và
network từ các shard có thể **hàng trămMB đến vàiGB**, không phải105,6MB.

Nên dựtrù vàiGB disk cho model/dependencies/cache. Đừngupload cảvenv hoặc model
cache cũ; dependencies có thể nhiềuGB và đã có mộtphần trong runtimecloud.

## 4. Cấu hình T4 đề xuất

T4 có16GBGDDR6 theo[NVIDIA](https://www.nvidia.com/en-us/data-center/tesla-t4/),
khác GPU4GB local. Colab/Kaggle không bảo đảm luôn cấp đúngT4; kiểmtra`nvidia-smi`.
Nếu Kaggle cấp2T4, pilot này dùng **1GPU**, không cần DDP cho vài trămclip.

- PhoWhisper-small HF đúngsource/revision; không dùng native.pt hoặcCT2model.bin
  làm checkpointLoRAtraining.
- Freezeencoder/baseweights, LoRAq/v decoder self+crossattention, r4/alpha8/
  dropout0,05/biasnone. Phải kiểm tra tên trainable modules để không gắn cảencoder.
- FP16 (T4không có nativeBF16 như Ampere), batch4, accumulation2→effectivebatch8.
  Bắtđầusmoke; nếuOOM, batch2/accumulation4. Không hứa fit chỉtừ paramscount.
- Không cần4bit/8bit ngay với small trên16GB. Tránh thêm bitsandbytes/QLoRA khi
  chưa có memorybottleneck. Checkpointing bật khi cần; nếu không cần thì đỡcompute.
- LRkhởi điểm5e-5,max5epochs,warmupngắn; chọnbestdev không tựchọnlastcheckpoint.
- Cachelogmel trên ổVM, dynamicpadlabels; không quá trìnhdecodeaudiotừDrive/network
  trong mỗi minibatch. Whisperencoder vẫn thường pad30s dù clipngắn.
- use_cacheFalse khi train; inference/generate dùngcache phù hợp sau đó. Kiểmtra
  ít nhất có gradient/updateadapter, lossfinite vàencoderkhôngđượctrain.
- Không bậtcontroller/hotwords/beam5 đểđánhgiáLoRA đầu: chỉđổiweights, protocol
  baseline/trained phải giống nhau. HFWER vàCT2WER không so trộn engine.
- Tắt externaltrackers không dùng (`report_to=[]`) để tránh logindialog/đẩy log
  không chủý. Khôngprint transcript/secrets vào notebookpublic.

### Cacheencoder: tốiưu đợt2, không bắt buộc

Nếuencoder hoàn toànfrozen, deterministic vàkhôngaugmentaudio/mel mỗiepoch,
cóthể precomputeencoderhiddenstates mộtlần rồi chỉtraindecoderLoRA. Điều này
tránh5lần chạyencoder nhưng cần trainpath/collator hỗtrợ`encoder_outputs`, kiểmtra
loss/gradientparity. Một sample1500×768FP16~2,304MB:200–400clips~461–922MB,
lớn hơnmelcache nhưng vẫn làkhả năngđểthử. Khôngápdụng nếuupdateencoder hoặc
thayaudio/SpecAugment; cachecũ sẽsai. Với pilot nhỏ, làmcachemel trước, không
thêm phức tạp trước khi profilecho thấyencoderđáng tốiưu.

## 5. Thời gian train trênT4

**Chưa benchmarkT4/Kaggle/Colab.** Không có cơsở gọi số dướiđây là đo thực tế hoặc
khẳngđịnh nền tảng nào nhanh hơn nếu cùngT4. CPU,I/O,versions,sequence lengths,
checkpointing vàgenerationevaluation đều ảnhhưởng.

Dự toán đặtngânsách, với subset/cachedfeatures đãsẵn,1T4,batch4/accum2,frozenencoder:

- Phầntraining5epoch: **khoảng5–30phút** đểdựtrù, có thểngoàikhoảng này.
- Phiênđầu có setup/model/data/preprocess/dev/save: **dành20–60phút** nếu download/
  install thuận lợi; network/compatibility troubleshooting cóthể lâu hơn nhiều.
- Merge/CT2conversion vàbenchmarkproduction là bước riêng, chưa tính vào mốc đó.
- CảKaggleT4 vàColabT4 dùngcùngdựtoán, không tạo bảng thời gian khác nhau giảđođạc.

Cách ước lượng đúng hơn sau vài chụcsteps:

```text
N = sốcliptrain thực trong manifest
B = microbatch size, G = gradientaccumulation
steps/epoch = ceil(ceil(N/B)/G)      # 1GPU, khôngdrop_last
T_train ≈ 5 × steps/epoch × thời_gian_optimizer_step_đo_được
T_total ≈ T_setup + T_preprocess + T_train + tổngT_dev + T_save
```

**Ví dụ số học, không benchmark:**40phútaudio, trungbình12s/clip→N≈200;
B4/G2→25optimizersteps/epoch→125steps cho5epochs. Nếuđo được1/3/6s mỗi optimizer
step thì phầntrain tươngứng~2,1/6,25/12,5phút, chưa tínheval/setup. Những giátrị1/3/6
là scenarios, không phải tốcđộT4đãxácminh.

Đo20optimizersteps trong run cóscheduler đãđịnh5epochs, bỏvài stepwarmup,
CUDA-sync khi timing, tách evaltime. Không nhầm optimizerstep với microstep;
accumulation2có2microsteps/optimizerstep. Không đổi max_steps làm đổi scheduler
rồi coiresume là cùngtrajectory; cóthể dùng runprofile riêng rồi restart từbase.

5epochs trên40phút là3h20phút audio exposures lặp, **không phải3h20phút dữliệu
độc lập**. Datasetít cóthể overfit; trainloss giảm không chứngminhWER giảm.

## 6. Đẩy code/data lên thế nào?

### Gói tốithiểu nên chuẩn bị (chưa được tạo trong task này)

```text
code/
  requirements-lora.txt
  prepare_vimd_pilot.py
  train_lora.py
  train_notebook.ipynb          # dùngchung, chỉđổiPATH theo platform
vimd-pilot-55m.tar.gz
  audio/...
  train.json
  validation.json
  test.json
  provenance.json             # revision,license,groups,duration,hashes
```

CodeđểGitHub(commit/tagđãtest) hoặccodezipnhỏ, data/model táchriêng. Repo hiện có
nhiều fileuncommitted/untracked vàtrainerFP32chưahỗtrợLoRA: cloneHEAD/gitarchiveHEAD
không tự lấyđược workingtreehiện tại. Khôngupload mùquáng notebookKagglelegacy,
`models/`, `.venv/`, toàn`outputs/`, `.env`, `kaggle.json` hoặc token.

Chỉcài trainingdeps cầnthiết (Transformers,PEFT,Accelerate,SoundFile,Jiwer,
Safetensors;Datasetsnếuprepare). Không cầnGradio/CT2ởbướctrain. ƯutiêngiữTorch/CUDA
củaruntime trước, pincompatibility sauimport/forward-backward smoke; khôngpip-U
mọithứ hoặcchép localvenvPython3.14 lênruntimekhác. Restartkernel nếu thaylibs.

### Kaggle

1. Saukhiđượcphép, tạo **privateDataset** chứa subsetarchive+codezip; cóthểattach
   thêm approvedHFbase riêng đểtránhdownloadlại. Khôngpublic ViMDderiveddata tựđộng.
2. Importnotebook, AddInput, chọnGPU; kiểmtraGPUthực/quotaUI. Không hứaluôn2T4
   hayquotagiờcốđịnh. BậtInternet khi cần dependencies/Hub hoặcprovisionwheels/model.
3. Input vídụ `/kaggle/input/<slug>/` làreadonly; extract/copy vàtrain trong
   `/kaggle/working/...`. Đừng ghi checkpointtronginput.
4. Saveadapter+trainerstate/provenance/metrics vào`/kaggle/working/run/`, dùng
   SavedVersion/outputsđểgiữkếtquả. Xácminh files đãsave trongversion sau khi chạy;
   khôngcoi interactiveVMdisk luônpersistent.
5. Nếu token cầnthiết, dùngKaggleSecrets/read-onlyHFaccesstoken, khônghardcode.

### Google Colab

1. MởipynbtừGitHubhoặcupload; chọnGPU,kiểmtraT4thực. [FAQColab](https://research.google.com/colaboratory/faq.html)
   nói resource/GPU/limits thayđổi, không đảm bảo phần cứng hayuptime.
2. Dữliệu/approvedbase đểDriveprivate hoặcHubprivate đãcóquyền. Copyarchive về
   `/content/`, extractlocal; **không đọctừngWAV từDrive mỗi minibatch**.
3. Code ở`/content/project`, data ở`/content/vimd-pilot`, cache/checkpoints ởlocal
   `/content/run`; cácpathlàvídụ, khôngphải folderđãcótrongrepo.
4. Copycheckpointnhỏ sangDrive sau mỗi epoch/checkpoint, khôngchờđếncuốimớicopy.
   `/content` làephemeral. [FAQ](https://research.google.com/colaboratory/faq.html)
   cũng khuyên giảmDriveI/O vàcopyarchive sangVM rồiunpacklocal.
5. Lưu notebookkhông đồngnghĩa lưumodeloutput. Táchcode/data/output; token qua
   ColabSecrets, khônginra/loggit/notebook.

### Output nên giữ

Adapterweights/config, optimizer/scheduler/RNGstate đủresume nếu cần, selected
checkpoint, baseID+revision+hash, manifest/datahashes, trainablemodulelist,
seed/versions,loss+devWER/CER từngepoch, testreportcuối. `save_total_limit=2` và
không savefullbase mỗi epoch. MergedHFcheckpoint chỉxuấtriêng mộtlần sauchọnbest.

Mergeadapter vào denseHFtrênCPU vàconvertCT2ởmôi trườngriêng/local sau đó;
merge/exportkhông tự đảm bảoWERCERparity. Baselineapprovedweights khôngghiđè.

## 7. Nền tảng nào nên chọn?

- **Kaggle**: tiện đểinput/code/datađượcđóngbăng theoDatasetversion vàlưuoutputs;
  hợp nhữngrunpilotlặplại. Nhớinputreadonly vàkiểmtraSaveVersion.
- **Colab**: tiện debugtươngtác,NotebookGitHub vàDrive; resourcekhôngguarantee,
  tránhđọcDrive trongtrainingloop.
- Với55phút và1T4, chọn nền tảng cóGPUđangavailable; dữliệuđãcache vàcodeổnđịnh
  quantrọng hơn tênnền tảng. Không cần multiGPU hoặcdistributedstreaming.

## Nguồn và kiểmtra

- [NVIDIAT4](https://www.nvidia.com/en-us/data-center/tesla-t4/):16GBGDDR6.
- [ColabFAQ](https://research.google.com/colaboratory/faq.html): resources/GPUdynamic,
  DriveI/O,localarchiveworkflow,VMpersistence.
- [HFstreamingguide](https://huggingface.co/docs/datasets/stream): IterableDataset,
  shufflebuffer,epochseeding,randomaccesslimitations.
- [Trainer](https://huggingface.co/docs/transformers/main_classes/trainer): training
  configs/scheduler/evaluation; future implementation phải dùngversionđãsmoke.
- [KaggleNotebooks](https://www.kaggle.com/docs/notebooks),
  [officialruntimeimage](https://github.com/Kaggle/docker-python): docswebretrieval
  chỉtrảthinJS shell nên không suyquota/acceleratorguarantee từHTMLđó. Paths và
  uploadflow cầncheck trongnotebookUIthực; chưa tạoaccount/job/APIupload.
- Datasetavailability vàsourcepins lấy từ
  [khảo sátViMD/LoRA](lora-under10h-datasets-20261117.md); khôngtảilạiaudio.

Sourcesnapshots tại`outputs/research/cloud-lora-pilot-20261117/`. Không có sốđo
trainingT4, selectedaudio/subset, adapter hoặccloudnotebookthựcthi trongtask này.
