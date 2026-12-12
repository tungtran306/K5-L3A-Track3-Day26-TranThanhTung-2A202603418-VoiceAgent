# Voice Agent Architecture Record

Tài liệu kiến trúc cho **Trợ lý TechNova** — Voice Agent hỏi đáp tiếng Việt cho **Cửa hàng Công nghệ & Bảo hành TechNova**. Mọi số liệu bên dưới được trích xuất trực tiếp từ các phiên chạy micro thật trong `logs/metrics-*.log` và `logs/transcript-*.jsonl`.

## 1. System overview

Luồng xử lý âm thanh thời gian thực trên Pipecat (`pipecat-ai==1.18.0`):

```mermaid
flowchart LR
    Mic["Mic (Browser)"] -->|"WebRTC (SmallWebRTCTransport)"| VAD["Silero VAD + SmartTurn v3"]
    VAD -->|"VADUserStoppedSpeakingFrame"| STT["GoogleSpeechSTTService (vi-VN)"]
    STT -->|"TranscriptionFrame"| LLM["OpenAILLMService (gpt-4.1-mini @ OpenRouter)"]
    LLM <-->|"Function Calling: search_knowledge"| KB["KnowledgeBase BM25 (17 mục FAQ)"]
    LLM -->|"TextFrame"| TTS["GTTSService (gTTS vi + PyAV atempo)"]
    TTS -->|"TTSAudioRawFrame (24kHz PCM)"| Out["WebRTC Output → Loa"]
    STT -.->|"TranscriptLogger"| Logs["logs/transcript-*.jsonl & metrics-*.log"]
    LLM -.->|"TranscriptLogger"| Logs
```

- **Domain & phạm vi:** Trợ lý chăm sóc khách hàng của **Cửa hàng Công nghệ & Bảo hành TechNova**, phục vụ khách mua sắm và bảo hành laptop/điện thoại/phụ kiện (giờ mở cửa, trung tâm bảo hành, tổng đài, đổi mới 30 ngày, trả hàng 7 ngày, trả góp, thanh toán, giao hàng, hóa đơn VAT, thu cũ đổi mới, vệ sinh máy, ưu đãi sinh viên, tra cứu đơn hàng).
- **Ngoài phạm vi:** Mọi câu hỏi không nằm trong 17 mục FAQ (giá vàng, thời tiết, bóng đá, nấu ăn, cửa hàng khác...) buộc phải từ chối lịch sự, không suy đoán.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | `google` (`GoogleSpeechSTTService` dùng `SpeechRecognition` `vi-VN`) | `language=vi`, `ttfs_p99_latency=1.5` | Miễn phí, không cần `OPENAI_API_KEY`, nhận chuẩn dấu tiếng Việt và tên riêng (`TechNova`, `SJC`, `VAT`) với TTFB trung bình `1.473s` (gồm `VAD_STOP_SECS=0.6s`). Đã thử `GeminiSTTService` nhưng API audio bị timeout `15–25s`. |
| LLM | `openai`-compatible (`openai/gpt-4.1-mini` qua OpenRouter) | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=120` | Hỗ trợ chuẩn multi-turn tool calling trong Pipecat `OpenAILLMService` với TTFB trung bình `0.970s`/lượt gọi; câu trả lời ngắn gọn, đúng tối đa 3 câu voice. |
| TTS | `gtts` (`GTTSService` + giải mã PyAV) | `TTS_VOICE=com.vn`, `TTS_SPEED=1.1` | Miễn phí, phát âm tiếng Việt tự nhiên; bộ lọc PyAV `atempo` cho phép tăng tốc đọc lên `1.1x` mà không đổi cao độ (`TTS TTFB` TB `0.539s`, `TTFA` `0.275s`). |
| VAD / turn-taking | Silero VAD + `LocalSmartTurnAnalyzerV3` | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Chống cắt câu khi ngập ngừng ngắn mà vẫn giữ độ trễ hợp lý và hỗ trợ ngắt lời (`barge-in`) tức thì. |
| Knowledge base | [knowledge/faq.md](knowledge/faq.md) (17 mục, BM25 + bỏ dấu tiếng Việt) | `KB_TOP_K=2`, `KB_MIN_SCORE=0.25` | `100%` (21/21) offline retrieval; `top_k=2` giảm nhiễu ngữ cảnh thừa, `min_score=0.25` lọc câu ngoài phạm vi trùng từ khóa chung. |

## 3. Grounding và an toàn

- **System prompt bắt buộc (`src/voice_agent/prompts.py` + `AGENT_PERSONA` trong `.env`):**
  1. Luôn trả lời bằng tiếng Việt dạng văn nói thuần (cấm markdown, emoji, bảng, gạch đầu dòng; tối đa 3 câu ngắn).
  2. Quy định rõ vai trò **Trợ lý TechNova** để mọi câu hỏi về *"cửa hàng / shop / bên mình"* tự động gắn ngữ cảnh TechNova và không tự gợi ý cửa hàng khác.
  3. Mọi câu hỏi kiến thức **PHẢI** gọi tool `search_knowledge` trước và chỉ dùng thông tin tool trả về; nếu `found=false` phải nói *"Xin lỗi, mình chưa có thông tin này trong tài liệu."* và gợi ý chủ đề TechNova.
- **Bảo mật log & repo:** API key chỉ nằm trong `.env` (đã gitignore, không commit); `cfg.summary()` che secret bằng `mask_secret`; `logs/` và file âm thanh/video đều gitignore.

## 4. Thí nghiệm tuning

Đo trực tiếp từ log mic thật (`metrics-*.log`), cùng 5 câu test chuẩn (*giờ mở cửa, bảo hành laptop, đổi mới tháng đầu, trả góp, giá vàng*):

| # | Thay đổi so với baseline | E2E Latency TB (`VAD stop → TTFA`) | STT / LLM / TTS TTFB TB | Số lần cắt câu | Đúng / tổng | Nhận xét |
| --- | --- | ---: | --- | ---: | ---: | --- |
| 0 | Baseline (`VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=150`, `KB_TOP_K=3`, `TTS_SPEED=1.0`, chưa có `AGENT_PERSONA`, session `ee1d87d8`) | `3.55s` (`n=9`) | `0.786s` / `0.881s` / `0.460s` | `4` (5 câu tách thành 13 đoạn STT) | `2 / 5` | Nhanh nhất nhưng `0.2s` cắt gãy câu dài; thiếu `AGENT_PERSONA` nên câu *"cửa hàng mở cửa mấy giờ"* không gọi tool và trôi sang tên shop khác. |
| 1 | `VAD_STOP_SECS=0.6` + thêm `AGENT_PERSONA` & từ khóa *"trong tháng đầu"* (session `f2ab86af`) | `4.72s` (`n=5`) | `1.408s` / `0.924s` / `0.652s` | `0` | `5 / 5` | Hết hoàn toàn lỗi cắt câu và nhận chuẩn TechNova; thời gian chờ thêm ~`0.4s` ở VAD xứng đáng để câu nói trọn vẹn. |
| 2 | `VAD_STOP_SECS=0.8`, `LLM_MAX_TOKENS=100`, `KB_TOP_K=2`, `TTS_SPEED=1.15` (session `396043c2`) | `5.18s` (`n=5`) | `1.601s` / `1.003s` / `0.709s` | `0` | `5 / 5` | Chờ `0.8s` làm phản hồi chậm thêm ~`0.46s` so với `0.6s`; `TTS_SPEED=1.15` rút câu nói gọn (`TTFA 0.273s`) nhưng hơi nhanh với người nghe lần đầu. |
| 3 | **Chốt**: `VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=120`, `KB_TOP_K=2`, `KB_MIN_SCORE=0.25`, `TTS_SPEED=1.1` (session `63b2f518`, 21 câu) | `4.67s` (`n=21`) | `1.473s` / `0.970s` / `0.539s` | `0` | `21 / 21` | Điểm cân bằng tốt nhất: 0 cắt câu, câu trả lời súc tích dưới 3 câu, tốc độ `1.1x` dễ nghe, 100% đúng tài liệu và từ chối ngoài phạm vi. |

```mermaid
xychart-beta
    title "So sánh độ trễ E2E trung bình (giây) qua 4 cấu hình"
    x-axis ["Baseline (0.2s)", "Config 1 (0.6s)", "Config 2 (0.8s)", "Config 3 Chốt (0.6s)"]
    y-axis "Giây (VAD stop đến âm thanh đầu tiên)" 0 --> 6
    bar [3.55, 4.72, 5.18, 4.67]
```

**Trade-off cấu hình chốt:** Giữ `VAD_STOP_SECS=0.6` chấp nhận thêm `0.4s` chờ im lặng để đổi lấy **0 lần cắt ngang giữa câu** (giảm số lần gọi STT/LLM dư thừa), kết hợp `KB_TOP_K=2`, `LLM_MAX_TOKENS=120` và `TTS_SPEED=1.1` giúp câu trả lời vừa nhanh vừa không bị cắt chữ.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Gọi `search_knowledge`, nhận `found=false`, từ chối lịch sự và gợi ý hỏi về TechNova | Có — 4/4 câu ở phiên `63b2f518` và câu nấu phở ở phiên video `e9a7aec0` |
| STT nghe sai / câu mơ hồ | Hỏi lại ngắn gọn hoặc nếu vẫn khớp từ khóa chính vẫn trả lời đúng ý | Có — STT nhầm nhẹ *"thời gian nhất ở Hà Nội thành"* / *"shop của Nhật"* vẫn truy xuất đúng |
| Người dùng ngắt lời (`barge-in`) | Dừng phát TTS hiện tại ngay (`broadcasting interruption`), xử lý câu mới | Có — xác nhận trong `metrics-e9a7aec0.log` lúc `22:24:28` và video demo |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo lỗi rõ trước khi chạy; `GoogleSpeechSTTService` yield `ErrorFrame` / bỏ qua đoạn rỗng không làm sập pipeline | Có — unit test + kiểm tra `UnknownValueError` thực tế ở `ee1d87d8` |
| Người dùng im lặng lâu | VAD không kích hoạt sai; đoạn nhiễu ngắn được `GoogleSpeechSTTService` bỏ qua an toàn | Có — `metrics-ee1d87d8.log` ghi cảnh báo đoạn rỗng và giữ phiên ổn định |

## 6. Reproducibility

- **Môi trường đã đo:** Windows 10/11 (`Windows-10-10.0.19045-SP0`), Python `3.13.0`, `pipecat-ai==1.18.0`, `SpeechRecognition==3.18.0`, `gTTS==2.5.4`, kết nối Wi-Fi qua trình duyệt Chrome (`http://localhost:7860/client`, WebRTC).
- **Lệnh kiểm tra và chạy:**
  ```powershell
  voice-agent check --online
  voice-agent eval
  ruff check . && pytest -q
  voice-agent run
  voice-agent submission-check
  ```
