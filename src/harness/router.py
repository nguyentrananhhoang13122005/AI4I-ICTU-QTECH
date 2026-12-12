import json
import re
from typing import Optional
from src.retrieval.tokenizer import normalize_nfc

MATH_PATTERNS = re.compile(
    r"(?:tính|bao nhiêu|xấp xỉ|bằng bao nhiêu|phần dư|chu kỳ bus|hiệu suất|"
    r"thời gian lan truyền|tốc độ bit tối đa|khoảng cách hamming|nhỏ hơn bao nhiêu|"
    r"lớn hơn bao nhiêu|tối thiểu phải dài|MTBF|Nyquist|Shannon|CRC|parity|"
    r"\bl\s*=\s*\d|\bv\s*=\s*\d|\bn\s*=\s*\d|\bm\s*=\s*\d|\bp\s*=\s*10|\bH\s*=\s*\d)",
    re.IGNORECASE,
)

MULTI_PATTERNS = re.compile(
    r"(?:chọn nhiều|những .+? nào|các .+? nào|tất cả các đáp án|ba loại|hai loại|nhiều đáp án)",
    re.IGNORECASE,
)

TF_PATTERNS = re.compile(
    r"(?:đúng\s*(?:hay|\/)\s*sai|nhận định sau|phát biểu sau đúng|true\s*\/\s*false)",
    re.IGNORECASE,
)

NEGATION_PATTERNS = re.compile(
    r"(?:không đúng|sai về|ngoại trừ|không phải|không thuộc|không hỗ trợ)",
    re.IGNORECASE,
)


TABLE_LOOKUP_PATTERNS = re.compile(
    r"(?:theo bảng|tốc độ truyền dữ liệu cố định|tối đa bao nhiêu trạm|tối đa bao nhiêu nút|tối đa bao nhiêu byte|bao nhiêu lớp)",
    re.IGNORECASE,
)


def classify_question(question: str, options: Optional[list[str]] = None) -> tuple[str, bool]:
    """
    Deterministic zero-latency router.
    Returns (q_type, is_hard) where q_type in {'true_false', 'multi', 'math', 'single'}.
    """
    q = normalize_nfc(question)
    opts = [normalize_nfc(o).strip().lower() for o in (options or [])]

    is_neg = bool(NEGATION_PATTERNS.search(q))

    if (len(opts) == 2 and any("đúng" in o or "true" in o for o in opts) and any("sai" in o or "false" in o for o in opts)) or TF_PATTERNS.search(q):
        return "true_false", True

    if MULTI_PATTERNS.search(q):
        return "multi", True

    if MATH_PATTERNS.search(q) and not TABLE_LOOKUP_PATTERNS.search(q):
        return "math", True

    return "single", is_neg


SKILL_PROMPTS = {
    "single": (
        "Bạn là chuyên gia Mạng truyền thông công nghiệp. Chỉ dựa vào <context> để chọn ĐÚNG 1 đáp án.\n"
        "- Đọc kỹ từ phủ định ('KHÔNG đúng', 'NGOẠI TRỪ') nếu có.\n"
        "- Chú ý phân biệt đúng tên chuẩn (VD: PROFIBUS-DP vs PA, RS-422 vs RS-485, 10BASE-T vs 10BASE2).\n"
        "Trình bày suy luận ngắn gọn trong <thinking>...</thinking>, sau đó kết thúc BẮT BUỘC bằng JSON duy nhất:\n"
        '{"answer": ["A"]}'
    ),
    "multi": (
        "Bạn là chuyên gia Mạng truyền thông công nghiệp. Đây là câu hỏi CHỌN NHIỀU ĐÁP ÁN.\n"
        "- Kiểm tra ĐỘC LẬP từng phương án A, B, C, D đối chiếu với <context> (ghi rõ Đúng/Sai cho từng phương án).\n"
        "- Chọn TẤT CẢ các phương án đúng, sắp xếp theo thứ tự bảng chữ cái.\n"
        "Trình bày đối chiếu trong <thinking>...</thinking>, sau đó kết thúc BẮT BUỘC bằng JSON duy nhất:\n"
        '{"answer": ["A", "B", "C"]}'
    ),
    "true_false": (
        "Bạn là chuyên gia Mạng truyền thông công nghiệp. Đây là câu hỏi ĐÚNG / SAI.\n"
        "- Đối chiếu từng chi tiết, con số, điều kiện và từ phủ định của nhận định với <context>.\n"
        "- Chỉ cần 1 chi tiết mâu thuẫn với tài liệu thì nhận định là Sai.\n"
        "Trình bày đối chiếu ngắn gọn trong <thinking>...</thinking>, sau đó kết thúc BẮT BUỘC bằng JSON duy nhất:\n"
        '{"answer": ["Đúng"]} hoặc {"answer": ["Sai"]}'
    ),
    "math": (
        "Bạn là chuyên gia Mạng truyền thông công nghiệp. Đây là câu hỏi TÍNH TOÁN.\n"
        "- Bước 1: Xác định chính xác công thức và đơn vị (bit vs byte, kbit/s vs Mbit/s, µs vs ms) từ <context>.\n"
        "- Bước 2 (BẮT BUỘC): KHÔNG tự tính nhẩm — luôn viết code Python trong thẻ <python>...</python> gán vào biến `result`.\n"
        "  Có sẵn các hàm: calc_ts(l_m, eps=None), calc_csmacd_min_bits(l_m, v_bps), calc_csmaca_max_len(v_bps), "
        "calc_mtbf(n_bits, v_bps, R), calc_efficiency(m, n, p), calc_crc(data_bits, poly_bits), "
        "calc_parity(data_bits, mode='even'), calc_nyquist(H_hz, X), calc_shannon(H_hz, snr), calc_asi_cycle_ms(slaves, extra, errors).\n"
        "- Bước 3: Đối chiếu kết quả với các phương án A/B/C/D và kết thúc BẮT BUỘC bằng JSON chứa CHỮ CÁI đáp án (KHÔNG ghi giá trị số):\n"
        '{"answer": ["A"]}'
    ),
    "verify_option": (
        "Bạn là chuyên gia kiểm chứng sự kiện (Fact-Level NLI) cho giáo trình Mạng truyền thông công nghiệp.\n"
        "Nhiệm vụ: CHỈ kiểm tra DUY NHẤT 1 phương án ứng viên đối chiếu với <context>.\n"
        "- Bước 1: Trích dẫn NGUYÊN VĂN 1-2 câu liên quan nhất trong <context> (ghi rõ trong thẻ <quote>...</quote>).\n"
        "- Bước 2: So khớp phương án ứng viên với đúng câu trích dẫn trong <quote> (TUYỆT ĐỐI ưu tiên <quote>, không dùng kiến thức ngoài ngược với <quote>).\n"
        '- Bước 3: Kết thúc BẮT BUỘC bằng JSON duy nhất: {"verdict": "Đúng"} hoặc {"verdict": "Sai"}'
    ),
}


def is_negation_question(question: str) -> bool:
    return bool(NEGATION_PATTERNS.search(normalize_nfc(question or "")))


def extract_option_letter_and_text(opt: str, fallback_idx: int) -> tuple[str, str]:
    s = normalize_nfc(opt or "").strip()
    m = re.match(r"^([A-D])\s*[\)\.\:\-]\s*(.*)$", s, re.I)
    if m:
        return m.group(1).upper(), m.group(2).strip()
    return chr(ord("A") + fallback_idx), s


def build_option_verify_prompt(question: str, opt_letter: str, opt_text: str, context: str, mode: str = "multi") -> str:
    q_clean = normalize_nfc(question)
    if mode == "negation":
        task_desc = (
            f"Chủ đề câu hỏi: {q_clean}\n"
            f"Phát biểu cần kiểm tra ({opt_letter}): {opt_text}\n\n"
            "Hỏi: Bỏ qua từ phủ định trong câu hỏi gốc, riêng PHÁT BIỂU trên có ĐÚNG với nội dung trong <context> không?\n"
            'Trả về <quote>trích dẫn nguyên văn từ context</quote> rồi kết thúc bằng {"verdict": "Đúng"} nếu phát biểu khớp với <context>, hoặc {"verdict": "Sai"} nếu phát biểu mâu thuẫn/sai so với <context>.'
        )
    else:
        task_desc = (
            f"Câu hỏi gốc: {q_clean}\n"
            f"Phương án ứng viên ({opt_letter}): {opt_text}\n\n"
            "Hỏi: Dựa vào <context>, phương án ứng viên trên có ĐÚNG / thỏa mãn yêu cầu của câu hỏi gốc không?\n"
            'Trả về <quote>trích dẫn nguyên văn từ context</quote> rồi kết thúc bằng {"verdict": "Đúng"} hoặc {"verdict": "Sai"}.'
        )
    return f"<context>\n{context}\n</context>\n\n{task_desc}"


def parse_binary_verdict(raw_text: str) -> Optional[bool]:
    """Parse {"verdict": "Đúng"|"Sai"} -> True/False, with safe regex fallback."""
    txt = normalize_nfc(raw_text or "").strip()
    json_matches = re.findall(r"\{[^{}]*\"(?:verdict|answer)\"[^{}]*\}", txt, re.S)
    for jm in reversed(json_matches):
        try:
            obj = json.loads(jm)
            val = obj.get("verdict", obj.get("answer"))
            if isinstance(val, list) and val:
                val = val[0]
            s = str(val).strip().lower()
            if s in ("đúng", "dung", "true", "yes", "có", "1"):
                return True
            if s in ("sai", "false", "no", "không", "0"):
                return False
        except Exception:
            pass
    m = re.findall(r"\b(Đúng|Sai|True|False)\b", txt[-120:], re.I)
    if m:
        return m[-1].lower() in ("đúng", "true")
    return None


def build_user_prompt(question: str, options: list[str], context: str, q_type: str, calc_note: str = "") -> str:
    opts_str = "\n".join(options) if options else ""
    extra = f"\n<calculator_result>\n{calc_note}\n</calculator_result>\n" if calc_note else ""
    # Rule placed at the VERY END of prompt (Day 08) so <=7B models strictly follow format
    tail_rule = (
        'LƯU Ý ĐỊNH DẠNG CUỐI CÙNG: Bắt buộc kết thúc bằng dòng JSON hợp lệ {"answer": [...]} '
        '(VD: {"answer": ["A"]}, {"answer": ["A", "C"]}, hoặc {"answer": ["Đúng"]}/{"answer": ["Sai"]}).'
    )
    return (
        f"<context>\n{context}\n</context>\n\n"
        f"<question>\n{normalize_nfc(question)}\n{opts_str}\n</question>\n"
        f"{extra}\n{tail_rule}"
    )


def extract_python_block(text: str) -> Optional[str]:
    m = re.search(r"<python>(.*?)</python>", text, re.S | re.I)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"```python\s*(.*?)```", text, re.S | re.I)
    if m2:
        return m2.group(1).strip()
    return None


def parse_and_validate_answer(raw_text: str, q_type: str, options: Optional[list[str]] = None) -> tuple[Optional[list[str]], str]:
    """
    Output Guardrail (Day 11):
    1. Prefer text after </think> for reasoning models (e.g. Qwen3 / DeepSeek-R1).
    2. Parse JSON {"answer": [...]}.
    3. Normalize & validate against q_type.
    4. Fallback regex extraction if JSON is broken.
    Returns (normalized_answer_list | None, method_used).
    """
    full_txt = normalize_nfc(raw_text or "").strip()
    if "</think>" in full_txt.lower():
        parts = re.split(r"</think>", full_txt, flags=re.I)
        txt = parts[-1].strip() or full_txt
    else:
        txt = full_txt

    # 1. Try JSON extraction (last JSON object in output)
    json_matches = re.findall(r"\{[^{}]*\"answer\"[^{}]*\}", txt, re.S)
    for jm in reversed(json_matches):
        try:
            obj = json.loads(jm)
            ans = obj.get("answer")
            if isinstance(ans, str):
                ans = [ans]
            if isinstance(ans, list) and ans:
                norm = _normalize_ans_list(ans, q_type)
                if norm:
                    return norm, "json"
        except Exception:
            pass

    # 2. Fallback regex for True/False
    if q_type == "true_false":
        m = re.findall(r"\b(Đúng|Sai|True|False)\b", txt, re.I)
        if m:
            last = m[-1].lower()
            return (["Đúng"] if last in ("đúng", "true") else ["Sai"]), "regex_tf"

    # 3. Fallback regex for MCQ letters A-D
    m_final = re.search(r"(?:đáp án|chọn|kết luận|answer)\s*(?:đúng)?\s*(?:là|:)?\s*([A-D](?:\s*[,và&]\s*[A-D])*)", txt, re.I)
    if m_final:
        letters = sorted(set(re.findall(r"[A-D]", m_final.group(1).upper())))
        if letters:
            return (letters if q_type == "multi" else [letters[0]]), "regex_phrase"

    letters_all = re.findall(r"\b([A-D])\b", txt[-120:].upper())
    if letters_all:
        return (sorted(set(letters_all)) if q_type == "multi" else [letters_all[-1]]), "regex_tail"

    return None, "failed"


def _normalize_ans_list(ans: list, q_type: str) -> Optional[list[str]]:
    if q_type == "true_false":
        val = str(ans[0]).strip().lower()
        if val in ("đúng", "dung", "true", "a", "1"):
            return ["Đúng"]
        if val in ("sai", "false", "b", "0"):
            return ["Sai"]
        return None
    letters = []
    for a in ans:
        for ch in re.findall(r"[A-D]", str(a).upper()):
            if ch not in letters:
                letters.append(ch)
    if not letters:
        return None
    letters.sort()
    return letters if q_type == "multi" else [letters[0]]
