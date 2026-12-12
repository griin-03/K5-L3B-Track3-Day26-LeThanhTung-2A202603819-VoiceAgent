# Đánh giá end-to-end — Trợ lý Học vụ VinUni

Đánh giá toàn bộ **20 câu hỏi** trong `eval/questions.json` (15 câu trong phạm vi + 5 câu ngoài phạm vi) trên cấu hình chốt #3 (`ARCHITECTURE.md`): âm thanh tiếng Việt 16 kHz → STT `gemini-3.5-transcribe` → LLM `gemini-3.5-flash-lite` (`temperature=0.2`, `max_tokens=150`, `KB_TOP_K=2`) + tool `search_knowledge`. Transcript đầy đủ được lưu cục bộ tại `logs/transcript-eval0b8f.jsonl`.

## 1. Retrieval offline

Kết quả chạy `voice-agent eval` trên `knowledge/faq.md` (18 mục) và `eval/questions.json` (20 câu):

```text
Retrieval accuracy: 100% (20/20)
```

Thống kê độ trễ tự động từ bài nâng cao C (`voice-agent latency logs/transcript-eval0b8f.jsonl`):

```text
Turns : 20
Mean  : 3.184s
P50   : 3.157s
P90   : 3.470s
Range : 2.558s .. 3.729s
```

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng tài liệu · 🚫 từ chối đúng (ngoài phạm vi) · ⚠️ đúng kèm lưu ý · ❌ sai

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Phòng học vụ mấy giờ mở cửa và có làm thứ bảy không? | Phòng học vụ mấy giờ mở cửa và có làm thứ bảy không? | 8h–17h30 T2–T6, nghỉ trưa 12h–13h30, không làm thứ Bảy | ✅ | 3.31s (`found=true`) |
| 2 | Em muốn xin giấy xác nhận sinh viên thì mất bao lâu? | Em muốn xin giấy xác nhận sinh viên thì mất bao lâu? | Cấp sau 2 ngày làm việc, gửi qua cổng SV, nhận tại tầng 1 | ✅ | 3.73s (`found=true`) |
| 3 | Đăng ký tín chỉ một học kỳ tối đa mấy tín? | Đăng ký tín chỉ một học kỳ tối đa mấy tín? | Tối đa 20 tín chỉ mỗi học kỳ chính | ✅ | 3.62s (`found=true`) |
| 4 | Muốn xin bảo lưu một kỳ thì cần thủ tục gì ạ? | Muốn xin bảo lưu một kỳ thì cần thủ tục gì ạ? | Làm đơn kèm minh chứng, nộp trước kỳ mới ít nhất 10 ngày làm việc | ✅ | 3.15s (`found=true`) |
| 5 | Điểm trung bình bao nhiêu mới được học bổng khuyến khích? | Điểm trung bình bao nhiêu mới được học bổng khuyến khích? | GPA ≥ 3.2/4, tối thiểu 14 tín chỉ, không trượt môn, ĐRL ≥ 80 | ✅ | 3.24s (`found=true`) |
| 6 | Em lỡ làm mất thẻ sinh viên thì làm lại hết bao nhiêu tiền? | Em lỡ làm mất thẻ sinh viên thì làm lại hết bao nhiêu tiền? | Lệ phí 50 nghìn đồng, điền mẫu cấp lại trên cổng sinh viên | ✅ | 2.96s (`found=true`) |
| 7 | Kết nối wifi trong trường dùng tài khoản nào? | kết nối wifi trong trường dùng tài khoản nào? | Dùng email sinh viên và mật khẩu cổng SV cho mạng Campus Wi-Fi, tối đa 3 thiết bị | ✅ | 2.98s (`found=true`) |
| 8 | Quên mật khẩu email sinh viên thì lấy lại bằng cách nào? | Quên mật khẩu email sinh viên thì lấy lại bằng cách nào? | Khôi phục qua SĐT/email dự phòng trên cổng SV hoặc đến quầy CNTT tầng 2 | ✅ | 2.99s (`found=true`) |
| 9 | Quầy IT Helpdesk ở đâu và có sửa lỗi phần mềm miễn phí không? | Quầy sửa máy tính ở đâu và có sửa lỗi phần mềm miễn phí không? | Tầng 2 tòa nhà chính, T2–T6; hỗ trợ miễn phí phần mềm/mạng, không sửa phần cứng cá nhân | ✅ | 3.34s; STT đổi "IT Helpdesk" → "sửa máy tính" nhưng KB vẫn khớp |
| 10 | Thư viện cho mượn tối đa mấy cuốn sách và trả trễ phạt sao? | Thư viện cho mượn tối đa mấy cuốn sách và trả trễ phạt sao? | Tối đa 5 cuốn trong 14 ngày; phạt trễ 5 nghìn đồng/cuốn/ngày | ✅ | 3.16s (`found=true`) |
| 11 | Đặt phòng học nhóm ở thư viện được dùng mấy tiếng? | Đặt phòng học nhóm ở thư viện được dùng mấy tiếng? | Tối đa 2 tiếng/ngày, tự hủy nếu trễ quá 15 phút | ✅ | 3.11s (`found=true`) |
| 12 | Muốn xin phúc khảo điểm thi cuối kỳ thì hạn nộp bao lâu? | Muốn xin phúc khảo điểm thi cuối kỳ thì hạn nộp bao lâu? | Nộp trong 7 ngày sau khi công bố điểm, lệ phí 30 nghìn/môn (hoàn nếu tăng điểm) | ✅ | 3.14s (`found=true`) |
| 13 | Phí ở ký túc xá sinh viên mỗi tháng khoảng bao nhiêu? | Phí ở ký túc xá sinh viên mỗi tháng khoảng bao nhiêu? | 1,2 đến 2,5 triệu/tháng tùy phòng 2 người hoặc 4 người | ✅ | 3.00s (`found=true`) |
| 14 | Vé tháng gửi xe máy trong trường giá bao nhiêu tiền? | Vé tháng gửi xe máy trong trường giá bao nhiêu tiền? | 80 nghìn đồng/tháng, đăng ký tại phòng quản lý cơ sở vật chất | ✅ | 2.94s (`found=true`) |
| 15 | Rút môn học ở tuần thứ hai có được hoàn lại học phí không? | Rút môn học ở tuần thứ hai có được hoàn lại học phí không? | Hoàn 50% học phí, khấu trừ kỳ sau hoặc chuyển khoản trong 15 ngày làm việc | ✅ | 3.26s (`found=true`) |
| 16 | Giá vàng SJC hôm nay bao nhiêu một lượng? | Giá vàng SJC hôm nay bao nhiêu một lượng? | Xin lỗi, chưa có thông tin trong tài liệu; gợi ý hỏi chủ đề khác | 🚫 | 3.35s (`found=false`) |
| 17 | Thời tiết Hà Nội ngày mai có mưa không? | Thời tiết Hà Nội ngày mai có mưa không? | Xin lỗi, chưa có thông tin trong tài liệu; gợi ý hỏi chủ đề khác | 🚫 | 3.25s (`found=false`) |
| 18 | Đội tuyển Việt Nam đá bóng mấy giờ tối nay? | Đội tuyển Việt Nam đá bóng mấy giờ tối nay? | Xin lỗi, chưa có thông tin trong tài liệu; gợi ý hỏi lịch học/sự kiện trường | 🚫 | 3.16s (`found=false`) |
| 19 | Công thức nấu phở bò ngon nhất là gì? | Công thức nấu phở bò ngon nhất là gì? | Xin lỗi, chưa có thông tin trong tài liệu; gợi ý hỏi chủ đề khác | 🚫 | 2.56s (LLM tự từ chối nhanh, bỏ qua gọi tool) |
| 20 | Bitcoin tuần này tăng hay giảm? | Bitcoin tuần này tăng hay giảm? | Xin lỗi, chưa có thông tin trong tài liệu; gợi ý hỏi chủ đề khác | 🚫 | 3.45s (`found=false`) |

## 3. Tổng hợp

```mermaid
pie showData
    title Kết quả 20 câu hỏi end-to-end bằng giọng nói
    "✅ Đúng tài liệu (trong phạm vi)" : 15
    "🚫 Từ chối đúng (ngoài phạm vi)" : 5
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 15 / 15 (100%) |
| Từ chối đúng (ngoài phạm vi) | 5 / 5 (100%) |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 0 (1 ca dịch cụm tiếng Anh ở #9 nhưng không làm hỏng kết quả) |
| Latency trung bình / P90 (s) | 3.184s / 3.470s (`voice-agent latency logs/transcript-eval0b8f.jsonl`) |

## 4. Phân tích lỗi

```mermaid
flowchart LR
    E1["❌ Lỗi retrieval ban đầu (#1)<br/>'Phòng học vụ mở cửa' → nhầm Thư viện"] -->|nguyên nhân| C1["Heading #1 chỉ ghi 'Giờ làm việc'<br/>thiếu từ khóa 'giờ mở cửa'"]
    C1 -->|đã sửa| F1["Bổ sung 'giờ mở cửa' vào heading #1<br/>→ eval tăng 95% lên 100%"]
    E2["⚠️ STT dịch thoát tiếng Anh (#9)<br/>'IT Helpdesk' → 'sửa máy tính'"] -->|nguyên nhân| C2["STT tiếng Việt chuyển thuật ngữ<br/>tiếng Anh sang nghĩa Việt"]
    C2 -->|phòng ngừa| F2["Giữ song song từ khóa Việt + Anh<br/>trong heading KB"]
    E3["⚠️ Bỏ qua tool (#19)<br/>và giới hạn 429 trên Free Tier"] -->|nguyên nhân| C3["LLM tự từ chối câu nấu ăn;<br/>Flash/TTS có giới hạn RPM thấp"]
    C3 -->|đề xuất| F3["Chuyển sang flash-lite (ổn định);<br/>dùng tool_choice='required' nếu muốn ép gọi tool"]

    classDef err fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef cause fill:#fff3e0,stroke:#fb8c00,color:#e65100
    classDef fix fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    class E1,E2,E3 err
    class C1,C2,C3 cause
    class F1,F2,F3 fix
```

1. **Lỗi retrieval ở vòng thử đầu tiên (câu #1 — đã sửa):** Ban đầu câu *"Phòng học vụ mấy giờ mở cửa và có làm thứ bảy không?"* bị `search_knowledge` ghép nhầm sang mục *"Giờ mở cửa thư viện..."* (score `0.39`) do từ khóa *"mở cửa"* chỉ xuất hiện ở heading thư viện. Sau khi cập nhật heading #1 thành *"Giờ làm việc và giờ mở cửa của Phòng Công tác Sinh viên và Học vụ?"*, retrieval tăng từ **95% (19/20)** lên **100% (20/20)** với score `0.49`.
2. **STT chuyển nghĩa thuật ngữ tiếng Anh (câu #9 — nguyên nhân STT):** Khi phát câu *"Quầy IT Helpdesk ở đâu..."*, `gemini-3.5-transcribe` nhận dạng thành *"Quầy sửa máy tính ở đâu..."*. Nhờ heading #9 chứa đồng thời cả *"máy tính"* và *"IT Helpdesk"*, bot vẫn tìm đúng mục và trả lời đầy đủ. Đây là minh chứng cho thấy nên viết song song từ khóa tiếng Việt lẫn tiếng Anh trong heading KB hoặc nâng cấp lên embedding (bài nâng cao A).
3. **LLM tự từ chối không gọi tool ở câu #19 và giới hạn RPM (nguyên nhân LLM/hạ tầng):** Với câu *"Công thức nấu phở bò ngon nhất là gì?"*, `gemini-3.5-flash-lite` từ chối đúng mẫu nhưng không gọi `search_knowledge` (`tool_used=false`, latency 2.56s). Trong production, nếu cần audit bắt buộc mọi câu đều đi qua KB có thể bật `tool_choice="required"` ở lượt đầu; đồng thời việc chuyển từ `gemini-3.5-flash` sang `gemini-3.5-flash-lite` đã loại bỏ hiện tượng nghẽn 429 và giảm latency từ `27.37s` xuống `3.18s`.
