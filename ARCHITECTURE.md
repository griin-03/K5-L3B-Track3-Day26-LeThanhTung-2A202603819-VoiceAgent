# Voice Agent Architecture Record — Trợ lý Học vụ VinUni

Tài liệu kiến trúc cho **Day 26 — Voice Agent hỏi đáp tiếng Việt** (Lê Thanh Tùng, MSSV `2A202603819`, lớp `L3B`), kèm bài nâng cao C (đo latency tự động qua `TurnLatencyObserver` và lệnh `voice-agent latency`).

## 1. System overview

**Domain:** Trung tâm Hỗ trợ Học vụ & Công nghệ Thông tin Sinh viên (`knowledge/faq.md`, 18 mục).
**Người dùng mục tiêu:** Sinh viên cần tra cứu nhanh bằng giọng nói tiếng Việt trên trình duyệt về thủ tục học vụ, thư viện, thẻ sinh viên, Wi-Fi, tài khoản email, ký túc xá, gửi xe và hoàn trả học phí.
**Phạm vi:** 18 chủ đề học vụ & CNTT có trong `knowledge/faq.md`. Mọi câu hỏi ngoài tài liệu (giá vàng, thời tiết, bóng đá, nấu ăn, tiền điện tử…) đều bị từ chối lịch sự và gợi ý hỏi lại trong phạm vi hỗ trợ sinh viên.

```mermaid
flowchart LR
    U(["🧑 Sinh viên"]) -->|giọng nói| T1["WebRTC<br/>localhost:7860/client"]
    T1 --> VAD["Silero VAD<br/>stop 0.8s · conf 0.7"]
    VAD --> STT["STT<br/>gemini-3.5-transcribe · vi"]
    STT --> LLM["LLM (OpenAI-compat)<br/>gemini-3.5-flash-lite · temp 0.2"]
    LLM <-->|tool search_knowledge| KB[("📚 knowledge/faq.md<br/>18 mục · IDF n-gram")]
    LLM --> TTS["TTS<br/>gemini-3.8-flash-lite-tts / OpenAI"]
    TTS --> T2["WebRTC"] -->|giọng nói| U
    VAD -.->|"UserStoppedSpeaking"| OBS["⏱️ TurnLatencyObserver<br/>(Bonus C)"]
    TTS -.->|"BotStartedSpeaking"| OBS
    OBS -.-> LOG[("📝 logs/transcript-*.jsonl")]
    LLM -.-> LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,STT,LLM,TTS,OBS ai
    class KB,LOG data
```

Pipeline Pipecat chuẩn trong `src/voice_agent/bot.py`:

```text
Mic ─► transport.input ─► STT ─► user_aggregator (Silero VAD) ─► LLM ◄──► search_knowledge
                                                                  │
Loa ◄── transport.output ◄────────────────────────────── TTS ◄────┘
                                                                  └─► assistant_aggregator + TurnLatencyObserver ─► logs/transcript-*.jsonl
```

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| 🎙️ STT | Gemini `gemini-3.5-transcribe` (hoặc OpenAI `gpt-4o-transcribe`) | `AGENT_LANGUAGE=vi`, 16 kHz PCM | Nhận dạng tiếng Việt chính xác (TB ~1.05s/câu qua 20 câu đánh giá thực tế) |
| 🧠 LLM | Gemini OpenAI-compat `gemini-3.5-flash-lite` (`LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/`) | `temperature=0.2`, `max_tokens=150` | Nhanh hơn ~10 lần so với `gemini-3.5-flash` (1.34s vs 26.10s), hỗ trợ tool calling ổn định, `temperature=0.2` giúp bám sát tài liệu |
| 🔊 TTS | Gemini `gemini-3.8-flash-lite-tts` (`Kore`) / OpenAI `gpt-realtime-2.1-mini` (`marin`) | `speed=1.0`, hướng dẫn giọng ấm tiếng Việt | Đọc rõ số và câu tiếng Việt ngắn gọn |
| ⏱️ VAD / turn-taking | Silero VAD (`pipecat`) | `VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Mặc định 0.2s quá nhạy khi người nói ngập ngừng; 0.8s cân bằng giữa không cắt lời và độ trễ chấp nhận được |
| 📚 Knowledge base | `knowledge/faq.md` (18 mục học vụ & CNTT sinh viên) | `KB_TOP_K=2`, `KB_MIN_SCORE=0.2` | Top 2 đủ ngữ cảnh, giảm token prompt; đạt 100% (20/20) trên `voice-agent eval` |
| 📊 Latency Observer (Bonus C) | `TurnLatencyObserver` (`src/voice_agent/latency.py`) | Ghi `role="latency"` vào `logs/transcript-*.jsonl`, CLI `voice-agent latency` | Tự động đo thời gian lượt (`UserStoppedSpeakingFrame` → `BotStartedSpeakingFrame`), thống kê Mean / P50 / P90 mà không cần bấm giờ tay |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi sau STT"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|có| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|không| S["Gọi search_knowledge(query)"]
    S --> F{"found == true?"}
    F -->|true| R2["Trả lời ≤ 3 câu văn nói<br/>chỉ từ nội dung KB"]
    F -->|false| R3["Từ chối: 'Xin lỗi, mình chưa có<br/>thông tin này trong tài liệu.' + gợi ý"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2 ok
    class R3 no
    class C,F gate
```

- **Bắt buộc grounding (`src/voice_agent/prompts.py`):** System prompt yêu cầu mọi câu hỏi kiến thức phải gọi tool `search_knowledge` trước khi trả lời, chỉ dùng thông tin tool trả về, không bịa thông tin.
- **Định dạng phù hợp giọng nói:** Cấm markdown, emoji, ký hiệu đặc biệt, bảng và gạch đầu dòng; giới hạn tối đa 3 câu ngắn để TTS đọc tự nhiên và giảm thời gian nói.
- **Xử lý `found=false`:** Trả lời đúng mẫu *"Xin lỗi, mình chưa có thông tin này trong tài liệu."* kèm gợi ý hỏi chủ đề khác liên quan đến học vụ/CNTT sinh viên.
- **Bảo mật & log (`src/voice_agent/transcript.py`):** `logs/transcript-*.jsonl` chỉ lưu timestamp, `session`, `role` (`user`, `assistant`, `latency`), văn bản và số đo độ trễ; **không** ghi âm thanh gốc và **không** ghi API key. File `.env` và `logs/*` đều nằm trong `.gitignore` (kiểm tra tự động bởi `tests/test_release_safety.py`).

## 4. Thí nghiệm tuning

Đo thực tế trên cùng **6 câu hỏi đại diện** (5 câu trong phạm vi `#1, #5, #7, #10, #15` + 1 câu ngoài phạm vi `#16`), phát thành âm thanh tiếng Việt 16 kHz, nhận dạng qua `gemini-3.5-transcribe` (STT TB `1.07s`) và chạy LLM + function calling `search_knowledge`. Độ trễ lượt hiệu dụng = `VAD_STOP_SECS + STT + LLM (gồm tool call)`.

| # | Thay đổi so với baseline | STT TB (s) | LLM TB (s) | Latency TB (s) | P90 (s) | Bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | Baseline (`gemini-3.5-flash`, `VAD=0.2`, `temp=0.3`, `max_tokens=300`, `KB_TOP_K=3`) | 1.07 | 26.10 | 27.37 | 66.13 | Cao (0.2s) | 6/6 | Model bật reasoning + dễ chạm 429 trên Free Tier khiến latency vọt lên 27.37s; VAD 0.2s dễ cắt khi ngập ngừng |
| 1 | Đổi LLM `gemini-3.5-flash-lite`, `VAD_STOP_SECS=0.4` | 1.07 | 1.37 | 2.84 | 3.22 | Trung bình | 6/6 | Giảm latency **~9.6 lần** (27.37s → 2.84s), vẫn đúng 6/6; VAD 0.4s vẫn có rủi ro cắt khi nghỉ hơi dài |
| 2 | #1 + tăng `VAD_STOP_SECS=0.8` | 1.07 | 1.32 | 3.20 | 3.47 | 0 | 6/6 | Chậm thêm 0.36s so với #1 nhưng hết cắt lời khi sinh viên ngập ngừng giữa câu |
| 3 | #2 + `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `KB_TOP_K=2` (**Chốt**) | 1.07 | 1.34 | 3.22 | 3.33 | 0 | 6/6 | P90 giảm từ 3.47s xuống **3.33s**, câu trả lời ngắn gọn (2–3 câu), bám sát tài liệu, không lan man |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#7e57c2"}}}}%%
xychart-beta
    title "Độ trễ lượt trung bình theo cấu hình (giây, đo thực tế)"
    x-axis ["#0 Flash baseline", "#1 Lite VAD 0.4", "#2 Lite VAD 0.8", "#3 Chốt (K=2, 150tok)"]
    y-axis "giây" 0 --> 30
    bar [27.37, 2.84, 3.20, 3.22]
```

**Kết luận cấu hình chốt (#3) và trade-off:**
- Đổi từ `gemini-3.5-flash` sang `gemini-3.5-flash-lite` là cải thiện lớn nhất (giảm từ 27.37s xuống ~3.2s, tức nhanh hơn gần 9 lần) mà không làm giảm độ chính xác grounding (6/6).
- Giữ `VAD_STOP_SECS=0.8` đánh đổi thêm ~0.4s so với `0.4s`, nhưng tránh được lỗi cắt ngang câu khi người dùng ngập ngừng — trong hội thoại giọng nói, cắt nhầm câu gây sai ý tệ hơn chậm 0.4s.
- Giảm `KB_TOP_K=2`, `LLM_MAX_TOKENS=150`, `LLM_TEMPERATURE=0.2` giúp ổn định đuôi trễ (**P90 = 3.33s** trên tập tuning và **Mean = 3.184s, P90 = 3.470s** trên đủ 20 câu) và giữ câu trả lời ngắn, tự nhiên khi đọc thành tiếng.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự theo mẫu và gợi ý hỏi chủ đề học vụ/CNTT khác | ✅ 5/5 câu ngoài phạm vi trong `eval/questions.json` (#16–#20) đều từ chối đúng, 0 câu bịa |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn hoặc nhờ retrieval khớp từ khóa còn lại | ✅ Câu #9 STT nghe *"IT Helpdesk"* thành *"sửa máy tính"*, nhưng `search_knowledge` vẫn khớp đúng mục CNTT nhờ từ khóa *"máy tính"* và *"phần mềm"* |
| Người dùng ngắt lời (barge-in) | Với `ALLOW_INTERRUPTIONS=true`, bot dừng phát ngay khi phát hiện tiếng người nói và ghi `interrupted=true` vào transcript | ✅ Đã cấu hình trong `bot.py` (`user_mute_strategies=[]`); ghi chú dùng tai nghe để tránh echo tự ngắt |
| Provider lỗi 401 / 429 / timeout | `voice-agent check --online` báo rõ HTTP 401/429 trước khi chạy; xử lý backoff khi gặp 429 trên Free Tier | ✅ Đã kiểm chứng thực tế HTTP 401 khi dùng sai key và gặp/xử lý HTTP 429 trên Gemini Free Tier |
| Người dùng im lặng lâu | Bot giữ im lặng chờ lượt tiếp theo, không tự nói chen | ✅ Mặc định của `LLMUserAggregatorParams` kết hợp Silero VAD (`confidence=0.7`) |

## 6. Reproducibility

- **Môi trường:** macOS (Apple Silicon M1, 8 GB RAM), Python `3.12.14`, `pipecat-ai==1.18.0`, `openai==3.68.0`, `google-genai==3.9.0`, `pytest==8.4.2`, `ruff==0.17.7`.
- **Cấu hình chốt (`.env`):** `AGENT_NAME="Trợ lý Học vụ VinUni"`, `AGENT_LANGUAGE=vi`, `KNOWLEDGE_PATH=knowledge/faq.md`, `KB_TOP_K=2`, `KB_MIN_SCORE=0.2`, `LLM_MODEL=gemini-3.5-flash-lite`, `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true`.
- **Lệnh kiểm tra & chạy lại:**
  ```bash
  ruff check . && pytest -q
  voice-agent eval
  voice-agent latency logs/transcript-eval0b8f.jsonl
  voice-agent submission-check
  voice-agent run
  ```
