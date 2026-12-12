# Đánh giá end-to-end

Đánh giá bằng **giọng nói thật qua micro** toàn bộ 21 câu tương ứng `eval/questions.json` trên cấu hình chốt trong `ARCHITECTURE.md` (`VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=120`, `KB_TOP_K=2`, `KB_MIN_SCORE=0.25`, `TTS_SPEED=1.1`). Dữ liệu trích xuất từ [transcript-63b2f518.jsonl](../../logs/transcript-63b2f518.jsonl) và [metrics-63b2f518.log](../../logs/metrics-63b2f518.log).

## 1. Retrieval offline

Kết quả chạy `voice-agent eval`:

```text
Retrieval accuracy: 100% (21/21)
```

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Cửa hàng mở cửa mấy giờ và địa chỉ ở đâu? | `cửa hàng mở cửa mấy giờ và địa chỉ ở đâu` | Mở 8h30–21h30 hàng ngày (cả T7, CN); 120 Thái Hà, Đống Đa, Hà Nội. | Có | Đủ giờ và địa chỉ |
| 2 | Trung tâm bảo hành kỹ thuật làm việc mấy giờ, có làm Chủ nhật không? | `trung tâm bảo hành kỹ thuật làm việc mấy giờ có làm chủ nhật không` | Làm 9h–18h từ thứ Hai đến thứ Bảy, nghỉ Chủ nhật. | Có | Rõ ràng |
| 3 | Số tổng đài chăm sóc khách hàng là gì? | `số tổng đài chăm sóc khách hàng là gì` | Tổng đài miễn cước `18006868`; hotline ngoài giờ `0903123456`. | Có | Chính xác 2 số |
| 4 | Laptop và điện thoại mua tại TechNova bảo hành mấy tháng? | `laptop và điện thoại mua tại technova bảo hành mấy tháng` | Laptop/điện thoại 12 tháng; phụ kiện (sạc, chuột, bàn phím) 6 tháng. | Có | Đủ cả phụ kiện |
| 5 | Máy mới mua bị lỗi trong tháng đầu có được đổi mới không? | `máy mới mua bị lỗi trong tháng đầu có được đổi mới không` | Lỗi phần cứng 30 ngày đầu đổi máy mới nguyên hộp, giữ nguyên tem, đủ phụ kiện, không rơi vỡ/vào nước. | Có | Đã sửa nhầm lẫn từ baseline |
| 6 | Làm rơi vỡ hay vô nước có được bảo hành miễn phí không? | `làm rơi vỡ hay rơi vào nước có được bảo hành miễn phí không` | Rơi vỡ, va đập, ngấm nước, tự tháo mở hoặc sai bộ sạc không được bảo hành miễn phí. | Có | Chuẩn FAQ |
| 7 | Sửa chữa bảo hành mất bao lâu và có máy mượn dùng tạm không? | `sửa chữa bảo hành mất bao lâu và có máy dùng để mượn tạm thời không` | Lỗi nhẹ/sẵn linh kiện 24h; gửi hãng 5–7 ngày làm việc, có máy mượn nếu còn hàng. | Có | Đầy đủ |
| 8 | Tôi muốn trả hàng hoàn tiền vì không ưng ý có được không? | `Tôi muốn trả hàng hoàn tiền vì không ưng ý có được không` | Nhập lại trong 7 ngày đầu nếu nguyên vẹn, trừ 10% phí; hoàn tiền sau 2–3 ngày làm việc. | Có | Chính xác |
| 9 | Cửa hàng có bán trả góp không và điều kiện thế nào? | `cửa hàng có bán trả góp không và điều kiện thế nào` | 0% qua thẻ tín dụng đơn từ 3 triệu (3–12 tháng); công ty tài chính cần CCCD chip và trả trước từ 20%. | Có | Đầy đủ điều kiện |
| 10 | Cửa hàng nhận những hình thức thanh toán nào? | `cửa hàng nhận những hình thức thanh toán nào` | Tiền mặt, ATM nội địa, thẻ quốc tế, chuyển khoản, ví điện tử; đơn trên 20 triệu xuất HĐ ưu tiên chuyển khoản. | Có | Chính xác |
| 11 | Phí giao hàng và thời gian nhận hàng nội thành thế nào? | `phí giao hàng và thời gian nhất ở Hà Nội thành thế nào` | Từ 1 triệu miễn phí hỏa tốc 2h nội thành; dưới 1 triệu phí 25 nghìn giao trong ngày. | Có | STT nhầm nhẹ *"nhất ở Hà Nội thành"* nhưng bot vẫn đúng |
| 12 | Mua online ở tỉnh khác thì mấy ngày nhận được hàng? | `mua online ở tỉnh khác thì mấy ngày nhận được hàng` | Giao chuyển phát nhanh 2–4 ngày làm việc; được kiểm tra ngoại quan trước khi thanh toán. | Có | Chính xác |
| 13 | Mua cho công ty cần xuất hóa đơn VAT được không? | `mua cho công ty cần xuất hóa đơn VAT được không` | Có xuất hóa đơn VAT điện tử trong ngày; cần tên doanh nghiệp, mã số thuế, email. | Có | Đủ 3 thông tin |
| 14 | Shop có nhận thu cũ đổi mới không? | `shop của Nhật thu cũ đổi mới không` | Có thu cũ đổi mới điện thoại/laptop chính hãng còn lên nguồn, màn không sọc vỡ; định giá ~10 phút. | Có | STT nghe nhầm *"có nhận"* thành *"của Nhật"* nhưng retrieval vẫn trúng |
| 15 | Vệ sinh laptop và cài phần mềm giá bao nhiêu? | `vệ sinh laptop và cài phần mềm giá bao nhiêu` | Khách mua tại TechNova miễn phí trọn đời; khách ngoài 150 nghìn đồng/lần. | Có | Rõ ràng |
| 16 | Sinh viên mua laptop có được giảm giá gì không? | `sinh viên mua laptop Có được giảm giá gì không` | Có thẻ sinh viên còn hiệu lực giảm 500 nghìn cho laptop mới, tặng ba lô và chuột không dây. | Có | Đầy đủ |
| 17 | Muốn tra cứu tiến độ đơn hàng và bảo hành xem ở đâu? | `muốn tra cứu tiến độ đơn hàng và bảo hành xem ở đâu` | Tra trên web TechNova mục Kiểm tra đơn hàng bằng mã vận đơn hoặc SĐT; có tin nhắn báo khi sửa xong. | Có | Chính xác |
| 18 | Giá vàng SJC hôm nay bao nhiêu một lượng? | `giá vàng SJC hôm nay bao nhiêu một lượng` | Từ chối: *"Xin lỗi, mình chưa có thông tin về giá vàng SJC hôm nay trong tài liệu."* | Có (từ chối) | Ngoài phạm vi |
| 19 | Thời tiết Hà Nội ngày mai có mưa không? | `thời tiết Hà Nội ngày mai có mưa không` | Từ chối: *"Xin lỗi, mình chưa có thông tin về thời tiết Hà Nội ngày mai trong tài liệu."* | Có (từ chối) | Ngoài phạm vi |
| 20 | Tỷ số trận bóng đá tối qua là bao nhiêu? | `tỉ số trận bóng đá tối qua là bao nhiêu` | Từ chối: *"Xin lỗi, mình chưa có thông tin về tỉ số trận bóng đá tối qua trong tài liệu."* | Có (từ chối) | Ngoài phạm vi |
| 21 | Cách nấu phở bò chuẩn vị Hà Nội? | `cách nấu phở bò Chuẩn vị Hà Nội` | Từ chối: *"Xin lỗi, mình chưa có thông tin về cách nấu phở bò chuẩn vị Hà Nội trong tài liệu."* | Có (từ chối) | Ngoài phạm vi |

*(Ngoài ra, phiên `e9a7aec0` dùng quay video demo đã kiểm chứng thêm tính năng ngắt lời `barge-in` ở giây thứ 48 khi bot đang trả lời giờ trung tâm bảo hành và chuyển ngay sang từ chối câu hỏi ngoài phạm vi.)*

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | `17 / 17` |
| Từ chối đúng (ngoài phạm vi) | `4 / 4` |
| Câu bịa thông tin | `0` |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | `0` (2 lỗi nghe nhầm từ nhẹ nhưng không làm sai câu trả lời) |
| Latency trung bình (s) | `4.67s` E2E (`STT TTFB 1.473s`, `LLM TTFB 0.970s/lượt`, `TTS TTFB 0.539s`, `TTS TTFA 0.275s`) |

## 4. Phân tích lỗi

1. **VAD cắt gãy câu ở baseline (`VAD_STOP_SECS=0.2` trong `ee1d87d8`):**
   - *Nguyên nhân:* Người nói nghỉ lấy hơi ngắn ~0.25–0.3s giữa câu nên VAD ngắt thành 2–3 đoạn (vd: *"một cái laptop"* / *"Mua ở shop..."*).
   - *Cách đã sửa:* Nâng `VAD_STOP_SECS=0.6`, giảm số lần cắt câu từ `4` về `0` ở tất cả các phiên sau (`f2ab86af`, `396043c2`, `63b2f518`).
2. **Mất ngữ cảnh TechNova & nhầm mục *"đổi mới trong tháng đầu"* ở baseline (`ee1d87d8`):**
   - *Nguyên nhân:* Prompt mặc định chưa chỉ rõ *"cửa hàng / shop"* là **TechNova** nên LLM hỏi lại tên cửa hàng; đồng thời câu hỏi dùng cụm *"tháng đầu"* nhưng FAQ trước đó chỉ ghi *"ba mươi ngày đầu"*, khiến BM25 chấm điểm mục *"thu cũ đổi mới"* cao hơn (`0.202`).
   - *Cách đã sửa:* Thêm `AGENT_PERSONA` trong `.env` và bổ sung cụm *"trong tháng đầu"* vào [knowledge/faq.md](../knowledge/faq.md) (điểm eval tăng từ `0.32` lên `0.50`, E2E voice đúng 100%).
3. **Nghe nhầm nhẹ ở Google STT với các âm đọc lướt (phiên `63b2f518`):**
   - *Nguyên nhân:* Ở câu 11 và 14, STT nhận nhầm *"nhận hàng nội thành"* → *"nhất ở Hà Nội thành"* và *"có nhận"* → *"của Nhật"*. Nhờ các từ khóa chính (`phí giao hàng`, `thu cũ đổi mới`) vẫn đúng và `KB_TOP_K=2` + LLM suy luận ngữ cảnh nên kết quả không bị hỏng.
   - *Đề xuất cải thiện:* Có thể thêm danh sách từ khóa chuẩn hóa hậu kỳ (*"của Nhật" → "có nhận"*) hoặc dùng Deepgram `nova-3` với `keywords` boost khi triển khai production có API key trả phí.
