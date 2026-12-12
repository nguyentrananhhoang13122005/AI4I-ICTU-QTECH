# 05 — HỎI–ĐÁP BẢO VỆ TRƯỚC BGK & CHECKLIST NỘP BÀI 14/12 – THI ĐẤU 18/12

> Bộ **12 câu hỏi "xoáy" sát thể lệ nhất** của Ban Giám khảo (đã cập nhật đầy đủ quy định tổng pipeline ≤ 7.0B & OCR Google Meet) và **Checklist hoàn thiện cuối cùng** cho đội `ICTU.QTech`.

---

## 1. 12 câu hỏi "xoáy" của Ban Giám khảo & Cách trả lời ghi điểm tuyệt đối

### Câu 1: *"Tổng số tham số toàn bộ pipeline suy luận của đội có thực sự ≤ 7.0B không?"*
- **Trả lời:** Dạ **chắc chắn ≤ 7.0B** ạ! Bọn em đã tính gộp **tất cả** mô hình tham gia lúc inference: `Qwen3-4B-Instruct-2507` (`4.022B`) + `Vietnamese_Embedding` (`0.568B`) + `Vietnamese_Reranker` (`0.568B`) + `Tesseract OCR` (`0.002B`) + `OpenCV SIFT` (`0B`) + `AST Python Calculator` (`0B`) = **Tổng đúng `5.16B ≤ 7.0B`** (dư an toàn `1.84B`). Ban đầu đội có thử `Qwen2.5-7B`, nhưng phát hiện cộng thêm Embedding/Reranker sẽ lên `8.75B` nên đã chủ động chuyển sang `Qwen3-4B` để tuân thủ tuyệt đối thể lệ BTC mà kết quả thậm chí còn cao hơn!

### Câu 2: *"Hệ thống có thực sự 100% Offline không? Làm sao chứng minh?"*
- **Trả lời:** Có ạ. Toàn bộ chỉ mục 1.185 chunks, chỉ mục SIFT 115 trang hình, trọng số Embedding, Reranker, `Qwen3-4B-Instruct-2507`, adapter RAFT QLoRA (118 MB) và Tesseract `vie+eng` đều đóng gói bên trong 2 Docker image công khai (`hoang30/ictu-qtech-{vllm,rag}:2026`). Mạng Docker `offline_net` đặt `internal: true`, khóa cứng `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` và đã kiểm thử pass 100% khi chạy `docker run --network none`.

### Câu 3: *"Dùng VLM (`Qwen2.5-VL-7B`) số hóa 125 hình vẽ có bị tính vào giới hạn 7B không?"*
- **Trả lời:** Dạ không ạ — theo đúng xác nhận của thầy Nguyễn Lương Hải và thầy Đỗ Mạnh Quang trong buổi phổ biến thể lệ, **tiền xử lý dữ liệu trước khi thi** (OCR PDF, VLM số hóa hình vẽ, xây chỉ mục) không tính vào giới hạn 7B lúc suy luận. Trong container runtime nộp BTC hoàn toàn **không chứa** VLM; việc nhận diện ảnh cắt hình vẽ lúc thi dùng thuật toán cổ điển **OpenCV SIFT (`0B` tham số neural, 0 VRAM)**!

### Câu 4: *"Đã dùng RAG (Hit@5 = 100%) rồi sao còn train RAFT QLoRA? Có bị overfit hay rò rỉ đề không?"*
- **Trả lời:** RAG giúp mở đúng trang sách, nhưng mô hình 4B–7B gốc vẫn hay bị ký ức cũ đè lên sách (VD: logic âm RS-232), lười viết `<python>` cho câu Toán và bỏ sót ý ở câu `multi`. **RAFT QLoRA** (Slide 6 BTC cho phép) dạy mô hình **kỹ năng thi mở**: tin `<context>`, luôn gọi `<python>`, duyệt đủ A/B/C/D. Để chống overfit, bọn em đã chạy script kiểm toán rò rỉ (`audit_qwen3_4b_forensic.py`) xác nhận **0/160 câu rò rỉ**, bật **Assistant-Only Loss Masking (`labels=-100`)**, xáo trộn 50% thứ tự `<doc>`, chỉ train 2 epoch (`r=16`, 118 MB) — kết quả đạt **`10/10 (100%)`** trên 10 câu Sample BTC (đã đảo A/B/C/D), **`30/30 (100%)`** Golden Set và **`114/120 (95.0%)`** Blind Test độc lập (**tổng `154/160 = 96.25%`**)!

### Câu 5: *"Các em thêm OCR đọc ảnh chụp Google Meet như thế nào? Có làm chậm hay vỡ định dạng đáp án không?"*
- **Trả lời:** Bọn em dùng **Tesseract LSTM (`vie+eng`)** siêu nhẹ (`0.002B`, 0 VRAM, chạy CPU mất **~0.25 giây/ảnh**), tích hợp sẵn bộ tiền xử lý (tự đảo Dark Mode, phóng to nội suy bicubic, tự tách slide 2 cột ngang `A. ... B. ...`, chuẩn hóa ký hiệu kỹ thuật `µs`/`ε` và biến thể `C.`/`C)`). Bọn em đã stress-test trên **110 ảnh giả lập Google Meet** (6 kiểu slide xấu gồm 720p mờ, Dark Mode, 2 cột, nghiêng 1.1°): đạt **`110/110 (100.0%)`** tách đúng đủ đáp án & khớp router, **`18/18 (100.0%)`** đọc chính xác chữ số câu Toán. Ngoài ra Web UI điền vào ô Quick-Paste để người thi liếc kiểm tra 1–2s rồi mới bấm `Ctrl+Enter`, tuyệt đối không gửi mù!

### Câu 6: *"Tại sao xây thêm Compiled KB v2? Có phải thêm kiến thức ngoài sách không?"*
- **Trả lời:** 100% nội dung Compiled KB v2 được tổng hợp trực tiếp từ 271 trang giáo trình (8 chuẩn bus Ch.4, 12 nhóm công thức, 6 mã hóa bit, 5 truy nhập bus, 4 thiết bị mạng Ch.3). Nhờ gom thông tin rải rác nhiều trang vào bảng so sánh chuẩn, **Hit@5 tăng từ 96.7% lên 100.0%**.

### Câu 7: *"Làm sao đảm bảo mô hình 4B không tính nhẩm sai ở câu hỏi Toán?"*
- **Trả lời:** Bọn em dùng **AST Python Calculator Sandbox (`0B`)** chạy 100% offline, chặn tuyệt đối `import`/`while`/IO/mạng, tích hợp sẵn **13 hàm công thức chuẩn giáo trình** + bộ đối chiếu kết quả số an toàn `_match_numeric_option()`. Nhờ đó độ chính xác Toán đạt **`37/39 (94.9%)`** (100% trên BTC Sample & Golden Set, 93.3% trên 30 câu Math Blind Test).

### Câu 8: *"Tại sao dùng tìm kiếm lai BM25 + FAISS thay vì chỉ Vector Search?"*
- **Trả lời:** Giáo trình có nhiều mã chuẩn gần giống nhau (`10BASE-T`/`10BASE2`/`10BASE5`, `RS-422`/`RS-485`, `PROFIBUS-DP`/`PA`). BM25 (dùng `pyvi` + regex bảo toàn mã kỹ thuật) bắt khớp chính xác mã/số, còn `Vietnamese_Embedding` bắt ngữ nghĩa tiếng Việt. Hợp nhất RRF ($k=60$) + `Vietnamese_Reranker` + 125 Hình vẽ VLM nâng **Hit@1 lên 86.7% (+10%)** và **Hit@5 = 100.0%**.

### Câu 9: *"Đội có thử nghiệm hướng nào thất bại không?"*
- **Trả lời:** Có 4 thử nghiệm thất bại được ghi nhận minh bạch bằng số liệu Ablation: (1) `per_option_boost` tụt 76.7%, (2) Zero-shot Option-Wise tụt 76.7%, (3) `Qwen3-4B` bản **Thinking Mode** vượt trần 90s (TB 123.8s), và (4) `repetition_penalty=1.08` làm tụt Math từ 26/30 xuống 22/30 → rollback ngay lập tức.

### Câu 10: *"Tại sao dùng `Qwen3-4B-Instruct-2507` (Non-Thinking) mà không bật Thinking Mode?"*
- **Trả lời:** Thực nghiệm Vòng 5 cho thấy Thinking Mode sinh chuỗi `<think>` dài gây timeout vượt 90s và thua ngay cuộc đua giơ tay. Bản `Instruct-2507` Non-Thinking kết hợp RAFT QLoRA vừa suy luận ngắn gọn đúng trọng tâm trong `<thinking>`, vừa đạt **`96.25%` trên 160 câu** và chỉ mất **~1.5–2.5 giây/câu** trên L40/A30!

### Câu 11: *"Nếu câu hỏi vượt 90s hoặc LLM xuất sai JSON thì sao?"*
- **Trả lời:** Harness có `time_budget_s = 70.0` (chắc chắn trả trước 90s) và Output Guardrail 4 tầng (`JSON` → `_match_numeric_option` → `auto-retry` → `regex fallback`), đảm bảo không bao giờ trả rỗng hay crash.

### Câu 12: *"Tại sao Web UI có thêm khung `📖 Xem trích đoạn giáo trình gốc`?"*
- **Trả lời:** Giúp đội thi đối chiếu tức thì căn cứ từ giáo trình (kèm số trang sách) ngay trên 1 màn hình duy nhất khi cần kiểm chứng nhanh trước lúc giơ tay, đồng thời minh bạch trước BGK rằng đáp án xuất phát 100% từ RAG giáo trình!

---

## 2. Checklist hoàn thiện tới hạn nộp Form **14/12** & ngày thi **18/12**

### Trước hạn nộp Form BTC (**14/12/2026**):
- [x] Hoàn tất tối ưu & kiểm chứng LIVE 160 câu (**`154/160 = 96.25%`**, 0% rò rỉ, **`5.16B ≤ 7.0B`**).
- [x] Hoàn tất & stress-test Screen-Capture OCR (**`110/110 = 100%`**) và Visual SIFT (**`20/20 = 100%`**).
- [x] Push 2 Docker image công khai lên Docker Hub: `hoang30/ictu-qtech-vllm:2026` & `hoang30/ictu-qtech-rag:2026` (Port **`9014`**).
- [x] Push toàn bộ mã nguồn sạch & bộ tài liệu lên GitHub: `https://github.com/nguyentrananhhoang13122005/AI4I-ICTU-QTECH`.
- [ ] **Đổ dàn ý [SLIDE_OUTLINE_ICTU_QTECH.md](file:///c:/Users/ADMIN/Desktop/hackathon/doc_plan/SLIDE_OUTLINE_ICTU_QTECH.md) (12 slide) vào Canva/PowerPoint → xuất `slide.pdf`** (nhớ điền tên đủ các thành viên & ảnh chụp màn hình Web UI).
- [ ] **Xuất [TECHNICAL_REPORT.md](file:///c:/Users/ADMIN/Desktop/hackathon/TECHNICAL_REPORT.md) sang Word/PDF** (render các sơ đồ Mermaid sang PNG sắc nét) để đính kèm mục tài liệu kèm theo.
- [ ] **Điền Form BTC trước hạn 14/12:** Link `docker-compose.yml` (raw GitHub hoặc Drive public), Link `slide.pdf`, Link GitHub `AI4I-ICTU-QTECH`, Link Báo cáo kỹ thuật.

### Ngày thi đối kháng chính thức (**18/12/2026**):
- [ ] Cả đội thống nhất phân công **2 vai trò thực chiến**: 1 bạn thao tác nhanh `Win+Shift+S` → `Ctrl+V` → kiểm tra 1–2s → `Ctrl+Enter` trên Web UI Port `9014`; 1 bạn theo dõi Google Meet để **bấm nút Giơ tay** ngay khi đáp án hiện ra!
- [ ] Khởi động kiểm tra `GET /health` trả `{"status":"ok","offline":true}` và test nhanh 2 câu (1 chữ, 1 toán) trước giờ G.
