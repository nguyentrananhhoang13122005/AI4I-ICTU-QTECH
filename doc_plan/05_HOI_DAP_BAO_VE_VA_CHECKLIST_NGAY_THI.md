# 05 — BỘ CÂU HỎI HỎI–ĐÁP BẢO VỆ TRƯỚC BGK & CHECKLIST NGÀY THI

> Tài liệu này chuẩn bị sẵn **10 câu hỏi Ban Giám khảo hay hỏi xoáy nhất** (cả đội học thuộc ý chính để ai cũng trả lời trôi chảy) và **Checklist công việc từ nay đến ngày thi 18/12/2026**.

---

## 1. 10 câu hỏi "xoáy" của Ban Giám khảo & Cách trả lời ghi điểm tuyệt đối

### Câu 1: *"Hệ thống của các em có thực sự 100% Offline không? Làm sao chứng minh?"*
- **Trả lời:** Có ạ. Toàn bộ chỉ mục (`bm25.pkl`, `faiss.index`), trọng số `Vietnamese_Embedding`, `Vietnamese_Reranker`, `Qwen2.5-7B-Instruct` và adapter `qwen25_7b_raft_lora_v2` đều đóng gói cục bộ. Trong Docker, bọn em khóa cứng `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, cấu hình mạng Docker `internal: true` chặn 100% Internet đi ra ngoài, và đã chạy kiểm chứng trực tiếp bằng lệnh `docker run --network none` (pass 8/8 Calculator, 30/30 Retrieval Hit@5 = 100%, FastAPI khởi động bình thường).

### Câu 2: *"Mô hình LLM các em dùng có đúng chuẩn ≤ 7B không?"*
- **Trả lời:** Đúng quy định Slide 6 của BTC ạ. Bọn em dùng `Qwen/Qwen2.5-7B-Instruct` (mô hình open-weight phân khúc 7B, giấy phép Apache-2.0, `6.53B` tham số non-embedding) kết hợp adapter QLoRA (`r=16`, chỉ `0.52%` tham số). Ngoài ra đội cũng đã thực nghiệm so sánh với `Qwen/Qwen3-4B` (4.0B) và sẵn sàng cấu hình dự phòng nếu cần.

### Câu 3: *"Đã dùng RAG tìm đúng 100% trang sách rồi thì tại sao các em còn fine-tune QLoRA? Có sợ bị học tủ (overfit) không?"*
- **Trả lời:** Bọn em áp dụng phương pháp **RAFT (Retrieval-Augmented Fine-Tuning)** của UC Berkeley. RAG giúp "mở đúng trang sách" (`Hit@5 = 100%`), nhưng model 7B gốc vẫn mắc 3 lỗi cố hữu: bị ký ức cũ đè lên sách (VD: logic âm RS-232), lười gọi `<python>`, và bỏ sót ý ở câu chọn nhiều đáp án. RAFT dạy model **kỹ năng đọc hiểu `<context>` và gọi công cụ tính toán**, không phải học thuộc sách. Để chống overfit, bọn em tách rò rỉ **0% trùng lặp** với tập test 30 câu, chỉ train **2 epoch**, bật **Assistant-Only Loss Masking** (`labels=-100` cho `<context>`), xáo trộn 50% vị trí tài liệu và dùng `lora_dropout=0.1`. Kết quả trên 30 câu test độc lập tăng từ **83.3% → 96.7%** ngay ở lượt chạy đơn (`votes=1`).

### Câu 4: *"Tại sao các em xây thêm Compiled KB? Có phải là thêm kiến thức ngoài sách không?"*
- **Trả lời:** Hoàn toàn không thêm kiến thức ngoài sách ạ — 100% nội dung trong Compiled KB v2 được biên dịch và tổng hợp trực tiếp từ các bảng/mục rải rác trong 271 trang giáo trình (8 chuẩn bus Chương 4, 12 nhóm công thức, 6 mã hóa bit Mục 2.7, 5 truy nhập bus Mục 2.5, 4 thiết bị mạng Mục 3.4). Việc biên soạn bảng tổng hợp giúp giải quyết các câu hỏi so sánh liên trang mà chia chunk đơn lẻ khó gom đủ trong 1 lần truy xuất, giúp **Hit@5 tăng từ 96.7% lên 100.0%**.

### Câu 5: *"Làm sao các em xử lý câu hỏi tính toán để model 7B không tính nhẩm sai?"*
- **Trả lời:** Bọn em tích hợp **Python Calculator Sandbox cô lập bằng AST** chạy 100% offline (`src/harness/calculator.py`), chặn hoàn toàn `import`/OS/IO/mạng, cung cấp sẵn 13 hàm công thức chuẩn của giáo trình (từ $T_s$, CSMA/CD, CSMA/CA, Nyquist, Shannon, hiệu suất, đến chia đa thức nhị phân CRC và chu kỳ AS-i). Model chỉ việc trích xuất tham số từ sách viết vào thẻ `<python>`, còn phép tính do CPU Python tính chính xác tuyệt đối.

### Câu 6: *"Hệ thống của các em xử lý lỗi OCR từ bản PDF scan 271 trang như thế nào?"*
- **Trả lời:** Sau khi OCR bằng `marker-pdf`, bọn em chạy script **Quality Gate** tự động kiểm tra đủ 271/271 trang, 23/23 bảng và 37/37 thuật ngữ khóa; phát hiện các lỗi đặc trưng của bản scan kỹ thuật như `Ω` bị đọc nhầm thành `2`/`12`, `10^-6` thành `10 6`, thiếu biến trong công thức $T_s$; từ đó chuẩn hóa Unicode NFC và vá ground-truth 8 trang công thức/bảng trọng yếu.

### Câu 7: *"Tại sao dùng tìm kiếm lai BM25 + FAISS mà không chỉ dùng Vector Search?"*
- **Trả lời:** Trong mạng truyền thông công nghiệp có rất nhiều mã chuẩn gần giống nhau (`10BASE-T` vs `10BASE2` vs `10BASE5`, `RS-422` vs `RS-485`, `PROFIBUS-DP` vs `PROFIBUS-PA`). Vector embedding mạnh về ngữ nghĩa tiếng Việt nhưng dễ nhầm mã kỹ thuật; ngược lại BM25 (kết hợp `pyvi` tách từ tiếng Việt + regex giữ nguyên mã kỹ thuật) bắt khớp từ khóa chính xác 100%. Trộn 2 nguồn bằng RRF ($k=60$) kèm truy vấn mở rộng phương án (*Option-Aware*) và Cross-Encoder Reranker giúp đạt **Hit@5 = 100%**.

### Câu 8: *"Trong quá trình làm có hướng nào các em thử nhưng thất bại không?"*
- **Trả lời:** Có 3 thực nghiệm thất bại rất giá trị ạ: (1) `per_option_boost` tìm riêng từng phương án rồi nhét chung vào Top-k làm các đáp án nhiễu đẩy mất trang công thức, khiến điểm tụt `90% → 76.7%`; (2) Zero-shot Option-Wise tách lẻ 4 ý ở câu `multi` khiến model 7B zero-shot quá khắt khe làm tụt điểm Multi xuống `16.7%`; (3) Thử `Qwen3-4B` Thinking Mode nhưng chuỗi `<think>` quá dài (TB `123.8s`) vi phạm trần `90s`. Nhờ đo Ablation bài bản, bọn em loại bỏ 3 hướng đó và chốt kiến trúc đạt **96.7%** với tốc độ TB **28.7s** (và ~6–10s trên vLLM).

### Câu 9: *"Nếu câu hỏi vượt quá 90 giây hoặc LLM sinh sai định dạng JSON thì hệ thống có bị crash không?"*
- **Trả lời:** Không ạ. Harness có **Time Budget (`70s`)** chủ động ngắt trước mốc 90s, và **Output Guardrail 3 tầng** (JSON parser → Auto-retry sửa format → Regex fallback → đáp án an toàn) đảm bảo 100% câu hỏi luôn trả ra định dạng hợp lệ, không bao giờ rỗng hay treo trận đấu.

### Câu 10: *"Tại sao dùng `votes=1` thay vì bỏ phiếu đa số `votes=3` ở bản cuối?"*
- **Trả lời:** Trước khi train RAFT QLoRA, `votes=3` giúp tăng điểm từ `83.3% → 90.0%` nhưng mất gấp đôi thời gian. Sau khi train RAFT QLoRA v2, độ ổn định của mô hình cao đến mức `votes=1` và `votes=3` cho **kết quả giống hệt nhau 30/30 câu (cùng đạt 96.7%)** → dùng `votes=1` vừa giữ nguyên đỉnh **96.7%** vừa nhanh gấp đôi để ăn trọn 15% điểm Latency!

---

## 2. Checklist công việc cho cả đội từ nay đến ngày thi

### Giai đoạn 1: Từ nay đến **16/12/2026** (Nộp Báo cáo + Mã nguồn / Checkpoint)
- [ ] **Cả đội đọc lướt bộ `doc_plan/00` → `05`** để nắm chung kiến trúc và chia phần thuyết trình / hỏi đáp.
- [ ] **Biên tập & Xuất Báo cáo Kỹ thuật sang PDF/Word** từ file gốc [TECHNICAL_REPORT.md](file:///c:/Users/ADMIN/Desktop/hackathon/TECHNICAL_REPORT.md) (điền tên đội, danh sách 3–5 thành viên, giảng viên cố vấn, render sơ đồ Mermaid thành ảnh sắc nét chèn vào báo cáo).
- [ ] **Tự soạn thêm 15–20 câu Blind Test (đề mù mới toanh)** từ cả 5 chương sách (do thành viên khác trong đội soạn, không cho xem trước) để chạy kiểm chứng độc lập xác nhận độ tổng quát ≥ 90%.
- [ ] **Kiểm tra yêu cầu định dạng nộp bài của BTC** (file sample + schema JSON/CSV input/output mà thầy Đỗ Mạnh Quang sẽ gửi gần ngày thi) → cập nhật `scripts/predict.py` khớp 100% định dạng BTC nếu cần.
- [ ] **Nộp đúng hạn 16/12/2026:** Báo cáo Kỹ thuật + mã nguồn + hướng dẫn triển khai (`DEPLOY_OFFLINE.md`) + adapter `qwen25_7b_raft_lora_v2` / Docker image.

### Giai đoạn 2: Ngày thi chính thức **18/12/2026**
- [ ] Mang sẵn USB / ổ cứng dự phòng chứa: Docker image `.tar`, thư mục trọng số `Qwen2.5-7B-Instruct` gốc + `qwen25_7b_raft_lora_v2`, và mã nguồn sạch.
- [ ] Bước 1 khi nhận máy GPU BTC: `docker load` → `docker compose up -d` → kiểm tra `curl http://127.0.0.1:8080/health` trả `{"status":"ok","offline":true}`.
- [ ] Chạy test thử 3 câu mẫu (1 single, 1 math, 1 multi) kiểm tra tốc độ thực tế trên GPU BTC (~6–10s/câu) và độ chính xác JSON trước khi bước vào vòng bảng Swiss Stage!
