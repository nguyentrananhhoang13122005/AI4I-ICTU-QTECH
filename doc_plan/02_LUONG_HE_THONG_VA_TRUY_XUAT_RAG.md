# 02 — LUỒNG HOẠT ĐỘNG HỆ THỐNG RAG & HARNESS (TỪNG BƯỚC MỘT)

> Tài liệu này theo chân **1 câu hỏi trắc nghiệm** từ lúc đi vào hệ thống cho tới lúc trả ra đáp án cuối cùng, giải thích rõ **từng module đang làm gì, nằm ở file nào, và tại sao phải thiết kế như thế**.

---

## 1. Sơ đồ luồng xử lý 1 câu hỏi (Runtime Pipeline)

```mermaid
flowchart TD
    IN["Đầu vào: Câu hỏi + Danh sách phương án A, B, C, D"] --> R["Bước 1: Deterministic Router\n(src/harness/router.py)"]
    R -->|"Phân loại 0ms:\nsingle | math | multi | true_false"| RET["Bước 2: Option-Aware Hybrid Search\n(src/retrieval/retriever.py)"]

    subgraph RETRIEVAL["Cụm Truy xuất 100% Offline"]
        RET --> BM["BM25\n(pyvi + giữ mã kỹ thuật)"]
        RET --> FA["FAISS Dense\n(Vietnamese_Embedding)"]
        BM --> RRF["Hợp nhất RRF (k=60)\nLấy Top-30 ứng viên"]
        FA --> RRF
        RRF --> CE["Cross-Encoder Reranker\n(Vietnamese_Reranker)\nChấm lại Top-6 hoặc Top-8"]
        CE --> EXP["Parent Expansion (Top-1, Top-2)\n+ Lost-in-the-Middle Reorder"]
    end

    EXP --> PROMPT["Bước 3: Ghép Skill Prompt chuyên biệt\n(<context> + <question> + luật JSON ở cuối)"]
    PROMPT --> LLM["Bước 4: Suy luận LLM Offline\n(Qwen2.5-7B-Instruct + RAFT QLoRA v2)"]

    LLM --> CHK{"Có phải câu Math?"}
    CHK -->|"Có"| PY["Bước 5: AST Python Calculator Sandbox\n(src/harness/calculator.py)"]
    PY -->|"Nếu lỗi hoặc ra 0.0\n-> tự retry 1 lần"| PY
    PY -->|"Trả Exact Python Result"| LLM2["LLM đối chiếu kết quả Python\nvới A/B/C/D -> chốt chữ cái"]
    LLM2 --> GUARD["Bước 6: Output Guardrail\n(Parse JSON -> Fallback Regex -> Auto-retry)"]
    CHK -->|"Không"| GUARD

    GUARD --> OUT["Đầu ra: JSON đáp án chuẩn + Log vết JSONL"]
```

---

## 2. Giải thích chi tiết từng bước hoạt động

### Bước 1: Deterministic Router (`src/harness/router.py` — hàm `classify_question`)
- **Hoạt động:** Dùng bộ luật regex chuẩn hóa Unicode (tốc độ **< 1 ms**, không tốn thêm 1 lượt gọi LLM!) để phân loại câu hỏi vào đúng 1 trong 4 nhánh:
  - `true_false`: Khi có 2 phương án Đúng/Sai hoặc cụm *"đúng hay sai"*, *"nhận định sau"*.
  - `multi`: Khi có cụm *"chọn nhiều"*, *"những ... nào"*, *"các ... nào"*.
  - `math`: Khi có từ khóa tính toán (*"tính"*, *"bao nhiêu"*, *"phần dư"*, *"chu kỳ bus"*, *"hiệu suất"*, *"CRC"*, *"Nyquist"*, *"Shannon"*, `l =`, `v =`...).
  - `single`: Các câu hỏi tra cứu 1 đáp án đúng (đánh dấu thêm cờ `is_hard=True` nếu có từ phủ định *"KHÔNG ĐÚNG"*, *"NGOẠI TRỪ"*).
- **Tại sao phải phân loại trước?** Mỗi dạng câu cần số lượng tài liệu khác nhau (`multi` cần Top-8 để phủ đủ các phương án; các dạng khác dùng Top-6 cho gọn), cần **Skill Prompt riêng** và riêng `math` sẽ kích hoạt **Python Calculator Sandbox**.

### Bước 2: Option-Aware Hybrid Retrieval (`src/retrieval/tokenizer.py` & `src/retrieval/retriever.py`)
- **Tại sao dùng TÌM KIẾM LAI (BM25 + Dense Vector)?**
  - **Dense Vector (`AITeamVN/Vietnamese_Embedding` trên FAISS):** Hiểu ngữ nghĩa tiếng Việt tốt khi câu hỏi diễn đạt khác từ ngữ trong sách (VD: *"đồng tải nguồn nuôi"* ↔ *"cấp nguồn qua đường bus"*).
  - **BM25 (`rank-bm25`):** Bắt chính xác 100% các mã kỹ thuật, con số và ký hiệu (`10BASE-T`, `RS-485`, `IEC 1158-2`, `31,25 kbit/s`, `Bảng 4.1`) mà vector embedding hay bị nhầm giữa các chuẩn gần nhau.
  - **Tokenizer chuyên biệt (`tokenizer.py`):** Dùng `pyvi` tách từ ghép tiếng Việt (`mạng_truyền_thông`, `đôi_dây_xoắn`) **đồng thời giữ nguyên vẹn các mã kỹ thuật chứa gạch nối/gạch chéo** (`RS-485`, `CSMA/CD`, `10BASE-T`) không bị xé vụn.
- **Tại sao là "Option-Aware" (Nhận thức phương án)?**
  - Với câu hỏi ngắn như *"Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn RS-232?"*, chỉ tìm bằng câu hỏi sẽ không biết 4 phương án A/B/C/D đang hỏi về điện áp, số dây hay số trạm.
  - Hệ thống chạy **2 truy vấn song song**: truy vấn câu hỏi gốc (trọng số `1.2`) + truy vấn câu hỏi ghép các phương án (trọng số `0.8`), rồi trộn bằng công thức **Reciprocal Rank Fusion (RRF, $k = 60$)**:
    $$\text{Score}(d) = \sum_{r} \frac{w_r}{60 + \text{rank}_r(d)}$$
  - Lấy Top-30 đoạn ứng viên tốt nhất đưa sang Reranker.

### Bước 3: Cross-Encoder Reranker + Parent Expansion + Lost-in-the-Middle Reordering
1. **Cross-Encoder Reranker (`AITeamVN/Vietnamese_Reranker`):** Đọc đồng thời cặp `(Câu hỏi + Phương án, Nội dung đoạn văn)` để chấm lại độ liên quan chính xác hơn hẳn Bi-Encoder, chọn ra Top-6 (hoặc Top-8 cho `multi`).
2. **Parent Expansion (`format_context`):** Với Top-1 và Top-2, hệ thống tự động thay đoạn con (~700 ký tự) bằng **toàn bộ trang cha tương ứng** (giới hạn tổng ngữ cảnh `max_chars = 8.500` ký tự) để LLM không bị đứt mạch công thức hay bảng biểu.
3. **Lost-in-the-Middle Reordering:** Nghiên cứu khoa học chỉ ra LLM chú ý tốt nhất ở **đầu** và **cuối** ngữ cảnh, và hay quên đoạn ở giữa. Do đó hệ thống tự động xếp: **`[Top-1, Top-3, Top-4, ..., Top-2]`** — đặt 2 tài liệu quan trọng nhất ở vị trí đầu và cuối `<context>`!

### Bước 4: Skill Prompts & Suy luận LLM (`src/harness/router.py` & `src/harness/solver.py`)
- **Thiết kế Prompt tối ưu cho model ≤ 7B:**
  - Ngữ cảnh bọc trong thẻ XML `<context><doc id="1" source="Trang sách 86">...</doc></context>` rõ ràng.
  - Yêu cầu suy luận ngắn gọn trong `<thinking>...</thinking>` trước khi kết luận.
  - **Đặt luật định dạng JSON ở VỊ TRÍ CUỐI CÙNG của prompt** (`{"answer": ["A"]}`) — kỹ thuật giúp model nhỏ tuân thủ định dạng gần như 100%.
- **Mô hình suy luận:** `Qwen/Qwen2.5-7B-Instruct` nạp thêm adapter **RAFT QLoRA v2** (`qwen25_7b_raft_lora_v2`), chạy ở chế độ **`votes=1` (`temperature = 0.0`)** hoàn toàn xác định (deterministic).

### Bước 5: Máy tính Python Sandbox Cô lập (`src/harness/calculator.py` — riêng cho câu `math`)
- **Tại sao BẮT BUỘC có máy tính Python?** Model 7B rất hay tính nhẩm sai phép chia/lũy thừa (VD: nhẩm sai `100.000.000 / 500.000 = 100` thay vì `200`, hoặc chia đa thức nhị phân CRC sai bit).
- **Cơ chế hoạt động (2 lượt khép kín):**
  1. **Lượt 1:** LLM đọc công thức trong `<context>` và viết đoạn code ngắn trong thẻ `<python>result = ...</python>` (nếu lượt 1 model quên viết `<python>`, Harness tự động yêu cầu trích xuất `<python>`).
  2. **Thực thi an toàn 100% Offline:** `safe_eval_code()` phân tích cây cú pháp **AST**, cấm tuyệt đối `import`, `open`, truy cập file/mạng/hệ điều hành; chỉ cho phép toán học + `print()` an toàn + **13 hàm công thức chuẩn của giáo trình**:
     - `calc_ts` ($T_s$), `calc_csmacd_min_bits`, `calc_csmaca_max_len`, `calc_mtbf`, `calc_efficiency`, `calc_crc`, `calc_parity`, `calc_bit_stuffing`, `calc_nyquist`, `calc_shannon`, `calc_asi_cycle_ms`, `calc_beb_prob`, `calc_ethernet_opt_eff`.
  3. **Calculator Sanity Guardrail:** Nếu code chạy lỗi cú pháp hoặc vô tình làm tròn đại lượng dương thành `0.0` (do nhầm đơn vị `s` vs `ms`), Harness tự nhắc model viết lại đúng đơn vị 1 lần.
  4. **Lượt 2:** Đưa `Exact Python Result` trả ngược vào `<calculator_result>` để LLM đối chiếu với A/B/C/D và xuất đúng **chữ cái đáp án**.

### Bước 6: Output Guardrail & Time Budget (`parse_and_validate_answer` + `solve`)
- **Bộ lọc đầu ra 3 tầng:** (1) Parse JSON cuối cùng `{"answer": [...]}` → (2) Chuẩn hóa đúng kiểu (`["A"]` cho single/math, mảng chữ cái đã sắp xếp `["A", "B", "C"]` cho multi, `["Đúng"]`/`["Sai"]` cho true_false) → (3) Nếu JSON hỏng: tự động retry 1 lần sửa format hoặc fallback bằng Regex, **tuyệt đối không bao giờ trả rỗng hay crash giữa trận đấu**.
- **Quản lý thời gian (`time_budget_s = 70.0`):** Mọi lời gọi LLM đều trừ dần quỹ thời gian thực tế để **chắc chắn trả kết quả trước mốc 90 giây** của BTC.
- **Ghi log vết JSONL:** Lưu đầy đủ câu hỏi, loại câu, đáp án, danh sách trang đã truy xuất, kết quả máy tính và thời gian thực thi (ms) để kiểm tra & gỡ lỗi.
