# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Trần Thanh Tùng — 2A202603418
- Lớp (L3A / L3B): L3A
- Domain đã chọn: Trợ lý Cửa hàng Công nghệ & Bảo hành TechNova

## Video demo

Dài 1–2 phút (~1 phút 27 giây), có đủ: bot chào khi kết nối, câu hỏi trả lời đúng theo tài liệu TechNova, ngắt lời bot giữa chừng (`barge-in`), và từ chối câu hỏi ngoài phạm vi.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1ynTybaOfBwB0zhSJCNGJ9SnYBRGAk-02/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Antigravity (AI Coding Assistant) | Gợi ý cấu trúc 17 mục FAQ & 21 câu eval cho domain TechNova; hỗ trợ viết adapter `GoogleSpeechSTTService`/`GeminiSTTService`/`GTTSService` trong `src/voice_agent/providers.py` (thay thế key OpenAI bằng Google STT, gTTS và OpenRouter); sửa lỗi encoding UTF-8 trên Windows PowerShell ở `cli.py`/`bot.py`; tổng hợp bảng số liệu trong `ARCHITECTURE.md` và `docs/EVALUATION.md` hoàn toàn từ file log chạy giọng nói thật của sinh viên. |
