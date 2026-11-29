# Ghép pretrained ASR không fine-tune trên máy4GB — khảo sát2026-11-17

## Phương pháp và giới hạn

Đã tìm trực tiếp trên Hugging Face Hub, đọc model cards/API metadata/config nhỏ
và README/license DeepFilterNet từ GitHub. **Không tải weights, không cài runtime
mới, không chạy inference các model được đề xuất.** Nguồn thô và revision/SHA
được giữ tại `outputs/research/asr-hybrid-20261117/verified-sources.json` và các
README/metadata snapshots bên cạnh. Không dùng kiến thức nhớ được để giả là kết
quả benchmark trên máy này.

Máy đo hiện tại: RTX3050Laptop4GB, RAM15GiB (khoảng7,1GiB available lúc khảo sát).
Runtime hiện tại Python3.14.8 overlay; nên thử engine mới trong môi trường riêng
Python3.12/phiên bản engine hỗ trợ, không nâng NeMo/k2 vào stack CT2 đang ổn.

Kết quả thực tế duy nhất mới có: [beam1/5 trên03/07/10](beam1-vs5-3samples-20261117.md).
Beam5giảm0,219điểm WER, tốn thêm15,48%thời gian, làm xấu07. Chưa promote beam5
hoặc một hybrid bất kỳ. Không có cam kết model dưới đây sẽ cải thiện WER/RTF.

## 1. Danh sách ưu tiên

### A. ChunkFormer-RNNT-Large-Vie — ứng viên khác kiến trúc đáng thử đầu tiên

- Model: [khanhld/chunkformer-rnnt-large-vie](https://huggingface.co/khanhld/chunkformer-rnnt-large-vie).
- Card ghi113Mparams, ChunkFormer/Conformer-family encoder + RNN-Transducer,
  fine-tuned sẵn khoảng5000h tiếng Việt. Người dùng **không cần fine-tune lại**.
- Runtime chính thức: package`chunkformer`; cần adapter riêng, không phải artifact
  CT2 và không thể đổi đường dẫn rồi dùng`WhisperModel`.
- Vai trò: ASR độc lập để so với PhoWhisper; sau đó làm nhánh chính hoặc nhánh
  thay thế trên đoạn khó nếu có bằng chứng lỗi bổ sung nhau.
- Lợi ích kỳ vọng: prior âm học/decoder khác Whisper, có cơ hội xử lý khẩu ngữ,
  dấu/từ Việt, tên/số và deletion khác nhau. Đây là giả thuyết, không bằng chứng.
- Resource: nhỏ hơn nhiều so với Whisper-large, nhưng chưa đo peakRAM/VRAM/RTF.
  Thử batch1, cùng fixed audio chunks trước; không copy`total_batch_duration=14400`
  trong model-card example lên GPU4GB. Internal`chunk_size=64`không phải64giây
  audio và không đồng nhất chunk25s của dự án.
- **License card: CC BY4.0**, có điều kiện attribution; không nhầm với bản CTC
  cùng tên gần giống vốn CC BY-NC4.0.
- Pin khảo sát:`9863592e00d6c02634c4ce2db8a4f3414f1ba7d6`.

**Ưu tiên khi cần một lựa chọn triển khai có license không chứa NC.** Phải đọc
đầy đủ điều khoản, code/runtime license và quyền dữ liệu trước public release.

### B. Zipformer30M RNN-T — ưu tiên chi phíCPU cho nghiên cứu cá nhân

- Upstream:[hynt/Zipformer-30M-RNNT-6000h](https://huggingface.co/hynt/Zipformer-30M-RNNT-6000h).
- Card ghi30Mparams, Zipformer + RNN-T, khoảng6000h tiếng Việt; tối ưu CPU.
- Bản streaming riêng:[hynt/Zipformer-30M-RNNT-Streaming-6000h](https://huggingface.co/hynt/Zipformer-30M-RNNT-Streaming-6000h).
  Với file offline hiện tại, thử bản non-streaming trước; không mặc định streaming
  chính xác tương đương. Card streaming cũng báo trade-off chất lượng.
- Vai trò: nhánh ASR nhanh chạyCPU, chỉ gọi PhoWhisper CT2 GPU trên đoạn được
  chọn. Hoặc dùng như independent recognizer để khảo sát disagreement trước.
- Có community ONNX INT8:
  [csukuangfj2/sherpa-onnx-zipformer-vi-30M-int8-2026-02-09](https://huggingface.co/csukuangfj2/sherpa-onnx-zipformer-vi-30M-int8-2026-02-09),
  chứa encoder.int8/decoder/joiner và trỏ upstream. Chưa xác minh conversion
  parity, memory hoặc quyền phân phối bản chuyển đổi.
- **License upstream: CC BY-NC-ND4.0**. Không phải mặc định được dùng thương mại
  hoặc phát hành derivative/quantized artifacts. Cần xem điều khoản/quyền tác
  giả khi dùng bản convert, liên hệ tác giả nếu chưa rõ. License Apache của
  sherpa-onnx engine không thay license của weights.
- Pin upstream:`ad6f873b5f5b6ed083821253a88d81afed2505c4`;
  streaming:`c122fdc21cea4894fd775e9d3fe66ebbc787e26b`;
  INT8 mirror:`83e140db6d23fbb8480fd5fb868f74ab80e7092c`.

Card có tốc độCPU do tác giả đo; **không áp con số đó lên laptop hiện tại**.
Dữ liệu có các nhãn được refine bằng Whisper, nên khác kiến trúc không chứng
minh lỗi độc lập hoàn toàn với PhoWhisper.

### C. wav2vec2-base-Vietnamese95M CTC — acoustic verifier/reranker nhẹ

- Model:[nguyenvulebinh/wav2vec2-base-vietnamese-250h](https://huggingface.co/nguyenvulebinh/wav2vec2-base-vietnamese-250h).
- Card ghi95Mparams, pretrain13k h âm thanh, fine-tune sẵn250h, output CTC.
- HF built-in`Wav2Vec2Processor`/`Wav2Vec2ForCTC`; có pretrained4-gram LM riêng.
- Vai trò phù hợp: score/đối chiếu ứng viên từ PhoWhisper bằng một acoustic
  model khác, thay vì LLM tự viết lại câu. Có thể thửCPU để không chiếm GPU4GB.
- CTC có thể chấm xác suất sequence ứng viên qua forward algorithm; phải dùng
  đúng tokenizer, blank ID, input/target lengths, accents/case/vocabulary.
  Xử lý OOV và length bias; không cộng trực tiếp raw CTC loss với Whisper
  avg_logprob như hai confidence cùng thang. Chọn/rank vẫn phải kiểm chứng.
- Chỉ chọn trong candidate có sẵn không phục hồi được lời bị mất khỏi mọi
  candidate. Đây không phải general-purpose hallucination detector.
- **Giới hạn card:16kHz, audio nên ngắn hơn10s.** Chunk hiện tại tới25s nên không
  phải drop-in scorer cho mọi chunk; cần subwindow/alignment hoặc khảo sát lại
  tài nguyên/độ đúng ở độ dài lớn. Không nối logit overlap tùy tiện.
- **License weights: CC BY-NC4.0**; không mặc định commercial.
- Pin:`69e9000591623e5a4fc2f502407860bcdc0de0b2`.

Lựa chọn CTC khác:[khanhld/chunkformer-ctc-large-vie](https://huggingface.co/khanhld/chunkformer-ctc-large-vie),
110M/3000h theo card, license cũng **CC BY-NC4.0**;
pin`311fc03558a895dc2b32957f2fb4236c7fb1455b`. Có long-form design tốt hơn để
khảo sát nhưng API lấy posterior/score cần đọc code riêng; chưa xác minh adapter.

### D. Zipformer ONNX tiếng Việt70k h — lựa chọn có upstream Apache

- Artifact:[csukuangfj/sherpa-onnx-zipformer-vi-2025-04-20](https://huggingface.co/csukuangfj/sherpa-onnx-zipformer-vi-2025-04-20).
- Card trỏ về[zzasdf/viet_iter3_pseudo_label](https://huggingface.co/zzasdf/viet_iter3_pseudo_label),
  ghi trained khoảng70k h. Metadata có encoder/decoder/joiner ONNX.
- Upstream card khai **Apache2.0**; card của bản convert không khai license riêng.
  Giữ provenance, kiểm tra điều khoản weights/convert, không chỉ nhìn license engine.
- Vai trò giống Zipformer30M: recognizerCPU độc lập/routing. Chưa đo kích thước
  runtime, RTF hoặc chất lượng; card upstream rất ít thông tin, không xếp hạng
  chất lượng chỉ từ số giờ training.
- Pin ONNX:`0fc3fea3ccd9c50b439755fa8a6aba546cb3a7d4`;
  upstream:`e827965a37aab92a4455566fac49c0e80a23afef`.

### E. Model lớn hơn cho nhánh khó — ưu tiên thấp hơn trên GPU4GB

**NVIDIA Parakeet-CTC0.6B Vietnamese–English**

- [nvidia/parakeet-ctc-0.6b-Vietnamese](https://huggingface.co/nvidia/parakeet-ctc-0.6b-Vietnamese),
  pin`b0493142b49458810324e3db8be9e8e07b4ebc17`.
- Card ghi600Mparams, FastConformer-CTC, khoảng2000h, Vietnamese–English CS,
  kèm pretrained4-gram LM/lexicon. Có thể nhận dạng/rerank không fine-tune.
- Cần NeMo (card nêu2.6), không phải CT2. License **NVIDIA Open Model License**,
  không phải MIT/Apache; đọc governing terms trước provision/deploy.
- Nặng hơn các lựa chọn trên, chưa chứng minh fit4GB hay có speedup tại đây.
  Card example dùng tên`...-vi`khác repo`...-Vietnamese`; khi tích hợp phải pin
  đúng local checkpoint, không copy lệnh auto-download một cách mù quáng.

**Whisper-large-v3-turbo / PhoWhisper-medium**

- [openai/whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo),
  pin`41f01f3fe87f28c78e2fbf8b568835947dd65ed9`; metadata808.878.080params,
  card hỗ trợvi, decoder giảm32→4layers, licenseMIT.
- Có CT2 conversion[dropbox-dash/faster-whisper-large-v3-turbo](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo),
  pin`0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf`. URL Mobius cũ redirect sang
  canonical repo này. Card ghiFP16 artifacts; phải kiểm tra nguồn/convert riêng.
- [vinai/PhoWhisper-medium](https://huggingface.co/vinai/PhoWhisper-medium),
  pin`55a7e3eb6c906de891f8f06a107754427dd3be79`, BSD3-Clause.
- Vai trò: second opinion trên một số chunk khó; đây vẫn cùng họWhisper, không
  đa dạng kiến trúc bằng RNNT/CTC. Chưa có bằng chứng tốt hơn small trên bộ này.
- Riêng turbo FP16 raw parameters khoảng1,62GB, **không phải peakVRAM**; activations,
  workspace/cache, beam và process khác có thể làm vượt4GB. Không giữ đồng thời
  small+turbo trênGPU mà chưa đo. INT8 hoặc chạy process riêng là hướng thử,
  không bảo đảm fit/không giảm chất lượng.
- Converter hiện tại của dự án chặn architecture không phải small; không dùng
  artifact lớn hơn bằng đổi tên file. Cần conversion/provenance path được duyệt.

### F. DeepFilterNet — mô hình tiền xử lý, chỉ khi có bằng chứng nhiễu

- [Rikorose/DeepFilterNet](https://github.com/Rikorose/DeepFilterNet),
  khảo sát commit`7b14b895fe7fc42cab72b4a4c1e49c982bd6404b`.
- Speech enhancement full-band48kHz, có Rust CPU runtime và các pretrained models
  (DeepFilterNet2/3). README ghi code+weights dualMIT/Apache2.0.
- Nhánh khả thi:`noisy chunk→enhancement CPU→PhoWhisper CT2`.
- Phải đổi sample rate đúng48kHz rồi về16kHz; compensate STFT/lookahead delay,
  giữ đúng độ dài/mapping về timelinegốc. Resample không phục hồi thông tin đã mất.
- Không bật cho mọi audio: có thể xóa phụ âm yếu/giọng nhỏ và làm xấu WER dù nghe
  sạch hơn. So raw/enhanced cùng fixed chunks, cùng references, đo WER/CER/deletions,
  không chỉ MOS/PESQ. Chưa có bằng chứng nhiễu là nguyên nhân chính của07/10.

## 2. Ghép như thế nào khi không train?

Không nối hidden states/ghép encoder-decoder của hai pretrained architecture tùy
ý: chúng khác tokenizer, feature dimensions và objectives, thường cần training.
Hướng không training phù hợp là **cascade/routing**, **candidate selection** hoặc
**audio enhancement front-end**.

### Thiết kế1 — ưu tiên hiệu suất

```text
audio → Silero VAD/chunks → ASR nhanh CPU (Zipformer hoặc ChunkFormer)
                               ├─ giữ kết quả theo policy đã kiểm chứng
                               └─ đoạn được chọn → PhoWhisper-small CT2 GPU
```

Chỉ một model giữGPU. CPU model/cache phụ thuộcRAM thực tế. Thời gian kỳ vọng:
`T≈T_fast + p*T_PhoWhisper + overhead`,p=tỷ lệ audio gọi nhánh sau. Có cơ hội
nhanh hơn PhoWhisper toàn file **chỉ nếu** first pass đủ nhanh và pđủ thấp.
Chưa có số đo p/latency/quality của router, không suy speedup từ parameter count.

Rủi ro lớn nhất là model nhận sai nhưng không bị gate phát hiện. Không chỉ dựa
vào avg_logprob: dữ liệu07đã có lỗi với score trông tốt. Gate có thể kết hợp output
rỗng/lặp, speech-text mismatch và vài budgeted second opinions; không gọi heuristic
là calibrated correctness probability. Routing policy cần thử trên dev trước.

### Thiết kế2 — ưu tiên độ chính xác

```text
PhoWhisper-small CT2 → các ứng viên khác nhau / đoạn cần kiểm tra
                                 ↓
                RNNT/CTC độc lập ở CPU hoặc lượtGPU riêng
                                 ↓
             rank bằng scorer chung hoặc đưa vùng bất đồng cho người dùng
```

ChạyhaiASR trên mọi đoạn sẽ tăng compute; chưa thể hứa vừa nhanh hơn vừa đúng hơn.
Hai model không tạo majority vote; không so raw confidence hai engine khác thang.
CTC sequence scorer có thể rank candidate pool nhưng cần xử lý token/length/OOV.
Không tự ghép hai nửa câu thành một câu mới hoặc nhờ LLM viết lại cảfile; câu
trôi chảy không chứng minh đúng audio. Nếu chưa có selector tin cậy, hiển thị hai
phương án thay vì âm thầm thay transcript.

## 3. Thứ tự thử đề xuất

1. **Benchmark từng model trước khi ghép.** Chọn một RNNT: ChunkFormer113M nếu
   ưu tiên licenseCCBY, hoặc Zipformer30M nếu nghiên cứu cá nhân và chấp nhận điều
   khoảnNC-ND/đã làm rõ quyền artifact. Không tải mọi model lớn cùng lúc.
2. Dùng cùng03/07/10, hoặc cả10nếu chi phí cho phép: cùng audio/chunk/reference,
   scorer giữ nguyên, không thêm glossary/normalizer. Đo WER/CER,S/D/I,RTF,
   model load/coldstart và peakRAM/VRAM bằng công cụ ngoài PyTorch cho CT2/ONNX.
3. So lỗi bổ sung nhau theo chunk, kể cả số/tên/từ Việt/English/deletion. Nếu model
   mới vừa nhanh vừa đúng hơn một cách đủ rộng, **thay model, không cần hybrid**.
4. Chỉ khi có complementarity và budget rõ mới thêm routing/reranker; so với
   baseline tốt nhất, không chỉ so với baseline yếu. Tính cảtime chạygate/loadmodel.
5. Bất kỳ threshold/config nào chọn bằng10file đều là dev. Có thêm audio thì giữ
   recording mới làm held-out; chưa có thì báo exploratory, không hứa generalization.

**Không ưu tiên hiện tại:** LLM/GPT-2 sửa toàn văn, punctuation model như cách giảm
WER (scorer đã bỏ dấu câu/case), ROVER nhiều model nặng, auto-denoise toàn file,
hoặc mở lại native/GPT-2 path cũ. Những hướng đó không có lợi ích đã đo tại đây.

## 4. Provenance và legal/runtime checklist

- Metadata/license là thông tin model card tại revision đã ghi, không phải tư
  vấn pháp lý hay kiểm duyệt độc lập mọi training data. Model-card leaderboard
  dùng datasets/text normalization khác nên không đem WERcard so với WERcủa ta.
- Không thể suy ra không có train/test overlap trên public YouTube chỉ từ tên
  dataset. Một số card liệt kê FLEURS/VietMed/training pseudo labels; cần xem split
  thật, không khẳng định contamination chỉ vì chung tên dataset.
- Pin revision, kiểm tra source/artifact hashes và conversion; đánh giá quyền
  thương mại/redistribution. License runtime không thay license weights.
- Không bật`trust_remote_code=True` hoặc tải model theo request. Review custom
  code/serialization; provision approved weights offline trong môi trường riêng.
- Model search/metadata fetch không phải proof engine đã cài được trênPython3.14
  hoặc model fitVRAM. Các lựa chọn mới **chưa được triển khai hay benchmark**.

Khuyến nghị chốt: **giữ PhoWhisper beam1 làm baseline; thử ChunkFormer-RNNT113M
hoặc Zipformer30M độc lập trước**, rồi mới quyết định thay model hay cascade.
