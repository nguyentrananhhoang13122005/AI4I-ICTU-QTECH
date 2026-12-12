# 02 — LUỒNG HOẠT ĐỘNG HỆ THỐNG RAG, OCR MÀN HÌNH & HARNESS

> Tài liệu này theo chân **1 câu hỏi trắc nghiệm** từ lúc BTC chiếu lên màn hình Google Meet cho tới lúc Web UI Port **`9014`** trả ra đáp án cuối cùng, giải thích rõ **từng module nằm ở file nào và tổng tham số = `5.16B ≤ 7.0B`**.

---

## 1. Sơ đồ luồng xử lý 1 câu hỏi (Runtime Pipeline — 100% Offline)

```mermaid
flowchart TD
    IN["Đề thi chiếu trên Google Meet\n(Win+Shift+S -> Ctrl+V hoặc gõ Quick-Paste)"] --> MODE{"Chế độ dán ảnh?"}
    MODE -->|"Mặc định: OCR đọc chữ"| OCR["Bước 0a: Screen-Capture OCR\nTesseract vie+eng (0.002B, ~0.25s CPU)\n(src/retrieval/screen_ocr.py)"]
    MODE -->|"Nếu có hình vẽ"| SIFT["Bước 0b: OpenCV SIFT Matcher\nKhớp Hình X.Y + Trang sách (0B, ~0.47s CPU)\n(src/retrieval/visual_matcher.py)"]
    OCR -->|"Điền sẵn Quick-Paste -> Ctrl+Enter"| R["Bước 1: Deterministic Router\n(src/harness/router.py, <1ms)"]
    SIFT --> R

    R -->|"Phân loại 4 nhánh:\nsingle | math | multi | true_false"| RET["Bước 2: Option-Aware Hybrid Search\n(src/retrieval/retriever.py)"]

    subgraph RETRIEVAL["Cụm Truy xuất 100% Offline (1.136B)"]
        RET --> BM["BM25 (1.185 chunks)\n(pyvi + giữ mã kỹ thuật)"]
        RET --> FA["FAISS Dense\n(Vietnamese_Embedding, 0.568B)"]
        BM --> RRF["Hợp nhất RRF (k=60) -> Top-30"]
        FA --> RRF
        RRF --> CE["Cross-Encoder Reranker\n(Vietnamese_Reranker, 0.568B)\nTop-6 hoặc Top-8"]
        CE --> EXP["Parent Expansion (bảo vệ chunk figure)\n+ Lost-in-the-Middle Reorder"]
    end

    EXP --> PROMPT["Bước 3: Ghép Skill Prompt chuyên biệt\n(<context> + <question> + luật JSON ở cuối)"]
    PROMPT --> LLM["Bước 4: Suy luận LLM Offline (4.022B)\nQwen3-4B-Instruct-2507 + RAFT QLoRA (vLLM bfloat16)"]

    LLM --> CHK{"Có phải câu Math?"}
    CHK -->|"Có"| PY["Bước 5: AST Python Calculator Sandbox (0B)\n(src/harness/calculator.py — 13 hàm sách)"]
    PY -->|"Lỗi / ra 0.0 -> auto-retry 1 lần"| PY
    PY -->|"Trả Exact Python Result"| LLM2["LLM đối chiếu kết quả Python\nvới A/B/C/D -> chốt chữ cái"]
    LLM2 --> GUARD["Bước 6: Output Guardrail\n(JSON -> _match_numeric_option -> Regex)"]
    CHK -->|"Không"| GUARD

    GUARD --> OUT["Web UI Port 9014: Đáp án chốt + Trang sách\n+ Kết quả Python + Trích đoạn giáo trình gốc"]
```

---

## 2. Giải thích chi tiết từng bước hoạt động

### Bước 0: Nạp đề siêu tốc từ Google Meet (`src/retrieval/screen_ocr.py` & `visual_matcher.py`)
- **0a. Screen-Capture OCR (`POST /ocr_question`, `Tesseract LSTM vie+eng`, `0.002B`, 0 VRAM):**
  - Giải quyết nút thắt lớn nhất của thể thức đối kháng: đề chiếu trên Google Meet không copy-paste được, gõ tay mất 25–35s (tính vào giới hạn 90s và dễ thua khi giơ tay).
  - Thành viên chụp vùng đề (`Win+Shift+S`) → nhấn `Ctrl+V` trên Web UI → ảnh tự động qua chuỗi tiền xử lý: **tự đảo màu Dark Mode**, phóng to nội suy bicubic, tăng tương phản, thêm viền trắng, chuẩn hóa ký hiệu kỹ thuật (`µs`, `ε`, `l=`, `xấp xỉ`), chuẩn hóa đầu mục `C.`/`C)` (`©)`, `€)`, `Œ€.`, `Cc.`) và **tự tách slide 2 cột ngang** (`A. ... B. ...` / `C. ... D. ...`) thành từng dòng sạch.
  - **Không tự gửi mù:** Kết quả điền vào ô Quick-Paste trong **~0.25 giây**, để người thao tác liếc mắt 1–2 giây kiểm tra số/mũ rồi bấm `Ctrl+Enter`.
  - **Kiểm chứng thực tế:** **`110/110 (100.0%)`** tách đúng đủ đáp án & khớp router (50 câu đợt 1 + 60 câu mới hoàn toàn qua 6 kiểu slide khó), **`18/18 (100.0%)`** bảo toàn chính xác tuyệt đối mọi chữ số câu Toán!
- **0b. Visual Figure Matching (`POST /match_figure`, `OpenCV SIFT + RANSAC`, `0B`, 0 VRAM):**
  - Nếu câu hỏi kèm sơ đồ/hình vẽ không có chú thích, chuyển sang chế độ `🔍 Khớp hình vẽ trong sách` rồi `Ctrl+V` → trả ngay `Hình X.Y — Trang sách Z` trong **0.47s CPU** (`20/20 = 100.0%` trên ảnh cắt JPEG) và tự chèn gợi ý hình vào câu hỏi!

### Bước 1: Deterministic Router (`src/harness/router.py` — `< 1 ms`)
- Phân loại câu hỏi vào đúng 1 trong 4 nhánh bằng luật regex chuẩn hóa Unicode: `true_false`, `multi`, `math`, `single` (kèm cờ `is_hard=True` cho câu phủ định `KHÔNG ĐÚNG / NGOẠI TRỪ`).
- `multi` lấy Top-8 đoạn để phủ đủ 4 phương án; các dạng khác lấy Top-6; riêng `math` kích hoạt Python Calculator Sandbox.

### Bước 2: Option-Aware Hybrid Retrieval (`src/retrieval/tokenizer.py` & `retriever.py`)
- **BM25 (`rank-bm25`)** với `pyvi` + regex bảo toàn nguyên vẹn mã kỹ thuật (`RS-485`, `CSMA/CD`, `10BASE-T`, `IEC 1158-2`) kết hợp **FAISS Dense (`AITeamVN/Vietnamese_Embedding`, `0.568B`)** trên **1.185 chunks** (gồm văn bản + Compiled KB v2 + 125 Hình vẽ).
- Chạy **2 truy vấn song song**: câu hỏi gốc (trọng số `1.2`) + câu hỏi ghép các phương án (trọng số `0.8`), trộn bằng **RRF ($k=60$)** lấy Top-30.
- **Cross-Encoder Reranker (`AITeamVN/Vietnamese_Reranker`, `0.568B`)** chấm lại Top-6 / Top-8 → **Parent Expansion** (mở rộng Top-1/Top-2 nhưng **bảo vệ chunk `figure` không bị ghi đè**) → **Lost-in-the-Middle Reordering** (`[Top-1, Top-3, ..., Top-2]`).

### Bước 3 & 4: Skill Prompts & Suy luận LLM (`Qwen3-4B-Instruct-2507 + RAFT QLoRA`)
- Mô hình chính: **`Qwen/Qwen3-4B-Instruct-2507`** (`4.022B`, phiên bản Non-Thinking chính thức, Apache-2.0) + adapter **RAFT QLoRA (`r=16`, 118 MB)** phục vụ qua **`vLLM` (`bfloat16`, `--enable-prefix-caching`)**.
- Chạy xác định (`votes=1`, `temperature = 0.0`), tốc độ dự kiến **~1.5–2.5 giây/câu** trên L40/A30.

### Bước 5: AST-Restricted Python Calculator Sandbox (`src/harness/calculator.py`, `0B`)
- Chặn tuyệt đối `import`, `while` (chống treo vòng lặp vô hạn), `open`, truy cập file/mạng; giới hạn `range` tối đa `100.000`; hỗ trợ `print()` an toàn + `bad_zero` Sanity Guardrail.
- Tích hợp **13 hàm công thức chuẩn giáo trình**: `calc_ts`, `calc_csmacd_min_bits`, `calc_csmaca_max_len`, `calc_mtbf`, `calc_efficiency`, `calc_crc`, `calc_parity`, `calc_bit_stuffing`, `calc_nyquist`, `calc_shannon`, `calc_asi_cycle_ms`, `calc_beb_prob`, `calc_ethernet_opt_eff` (**8/8 unit test PASS**).

### Bước 6: Output Guardrail & `_match_numeric_option()` (`src/harness/solver.py`)
- Chuỗi hậu kiểm 4 tầng không bao giờ trả rỗng hay crash:
  1. Parse JSON cuối `{"answer": [...]}` và chuẩn hóa theo loại câu (`["A"]`, `["A","B","C"]`, `["Đúng"]`/`["Sai"]`).
  2. **Zero-risk `_match_numeric_option()` fallback (riêng cho `math`):** Chỉ kích hoạt khi Python Calculator đã tính ra số chính xác nhưng lượt 2 LLM không xuất đúng JSON (đã cứu chính xác các câu `M08`, `M09` trên Blind Test mà **0/152** câu đang đúng bị ảnh hưởng!).
  3. Auto-retry sửa format 1 lần / fallback Regex.
  4. Quản lý quỹ thời gian `time_budget_s = 70.0` (chắc chắn `< 90s`), trả kèm `context_excerpt` để hiển thị khung **📖 Xem trích đoạn giáo trình gốc** trên Web UI.
