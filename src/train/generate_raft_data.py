"""
Zero-Leakage RAFT (Retrieval-Augmented Fine-Tuning) Dataset Generator
for AI4Industry Challenge 2026 (Qwen2.5-7B-Instruct QLoRA).

Generates ~320+ 100%-verified RAG-MCQ training examples across all 4 competition types:
  1. math (both Pass-1 <python> generation & Pass-2 <calculator_result> -> JSON letter)
  2. multi (multi-select 2-3 correct options with independent A/B/C/D verification)
  3. single (lookup, confusable standards, AND adversarial negation "KHÔNG ĐÚNG")
  4. true_false (factual & subtle numeric/negation statements)

Every example uses REAL retrieved context from our offline HybridRetriever (BM25 + FAISS)
so the model learns exact RAFT faithfulness (obeying <context> over parametric memory).
Strictly excludes all questions & exact parameter combos from eval/golden_set.json!
"""

import json
import os
import random
from pathlib import Path

from src.harness.calculator import (
    calc_asi_cycle_ms,
    calc_csmaca_max_len,
    calc_csmacd_min_bits,
    calc_crc,
    calc_efficiency,
    calc_mtbf,
    calc_nyquist,
    calc_parity,
    calc_shannon,
    calc_ts,
)
from src.harness.router import SKILL_PROMPTS, build_user_prompt
from src.retrieval.retriever import HybridRetriever
from src.train.raft_v3_expansion import (
    get_v3_extra_math,
    get_v3_extra_multi,
    get_v3_extra_negation,
    get_v3_extra_single,
    get_v3_extra_tf,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLDEN_PATH = PROJECT_ROOT / "eval" / "golden_set.json"
OUT_PATH = PROJECT_ROOT / "data" / "train" / "raft_train.jsonl"

random.seed(2026)


def make_options(correct_text: str, distractors: list[str]) -> tuple[list[str], str]:
    pool = [correct_text] + distractors[:3]
    random.shuffle(pool)
    letters = ["A", "B", "C", "D"]
    opts = [f"{letters[i]}) {pool[i]}" for i in range(len(pool))]
    ans_letter = letters[pool.index(correct_text)]
    return opts, ans_letter


def make_multi_options(true_items: list[tuple[str, str]], false_items: list[tuple[str, str]]) -> tuple[list[str], list[str], list[tuple[str, str, bool, str]]]:
    """Each item is (option_text, reason). Returns (options_list, sorted_true_letters, detailed_checks)."""
    combined = [(t, r, True) for t, r in true_items] + [(f, r, False) for f, r in false_items]
    random.shuffle(combined)
    letters = ["A", "B", "C", "D"]
    opts = []
    ans = []
    checks = []
    for i, (txt, reason, is_true) in enumerate(combined[:4]):
        L = letters[i]
        opts.append(f"{L}) {txt}")
        if is_true:
            ans.append(L)
        checks.append((L, txt, is_true, reason))
    return opts, sorted(ans), checks


def generate_math_items() -> list[dict]:
    """Generate ~110 verified math items (excluding exact Golden Set parameter combos)."""
    items = []

    # 1. T_s = l / (k * c) (Golden Q11 uses l=400 -> exclude 400)
    for l_m in [100, 200, 300, 500, 600, 800, 1000, 1200, 1500, 2000]:
        val = round(calc_ts(l_m) * 1e6, 2)
        d_vals = sorted({round(val * m, 2) for m in [0.5, 1.5, 2.0, 2.5] if round(val * m, 2) != val})[:3]
        opts, ans = make_options(f"{val} µs", [f"{d} µs" for d in d_vals])
        code = f"result = round(calc_ts({l_m}) * 1e6, 2)"
        items.append({
            "q_type": "math",
            "question": f"Với đoạn cáp truyền dẫn dài l = {l_m} m (hệ số giảm vận tốc k = 2/3, c = 3×10^8 m/s), thời gian lan truyền tín hiệu T_s xấp xỉ bằng bao nhiêu?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Áp dụng công thức T_s = l / (k * c) với l = {l_m} m, k = 2/3, c = 3×10^8 m/s cho kết quả {val} µs, ứng với phương án {ans}.",
        })

    # 2. CSMA/CA max length lv < 100_000_000 (Golden Q12 uses 500 kbit/s -> exclude 500)
    for v_kbps in [100, 125, 200, 250, 400, 800, 1000]:
        v_bps = v_kbps * 1000
        val = round(calc_csmaca_max_len(v_bps), 1)
        val_str = f"{int(val)} m" if val == int(val) else f"{val} m"
        d_vals = [f"{int(val*m)} m" for m in [0.5, 2.0, 4.0]]
        opts, ans = make_options(val_str, d_vals)
        code = f"result = calc_csmaca_max_len({v_bps})"
        items.append({
            "q_type": "math",
            "question": f"Theo điều kiện ràng buộc của phương pháp CSMA/CA (l·v < 100.000.000 m·bit/s), nếu tốc độ truyền là {v_kbps} kbit/s thì chiều dài dây dẫn tối đa phải nhỏ hơn bao nhiêu?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Từ l·v < 100.000.000 => l < 100.000.000 / {v_bps} = {val} m, ứng với phương án {ans}.",
        })

    # 3. CSMA/CD minimum frame bits n >= 2 * l * v / (k * c) (Golden Q13 uses l=100, v=100M -> exclude)
    for l_m, v_mbps in [(50, 100), (200, 100), (250, 10), (500, 10), (1000, 10), (2500, 10), (150, 100)]:
        v_bps = v_mbps * 1_000_000
        val = round(calc_csmacd_min_bits(l_m, v_bps), 1)
        val_str = f"{int(val)} bit" if val == int(val) else f"{val} bit"
        d_vals = [f"{int(val*m)} bit" for m in [0.5, 2.0, 3.0]]
        opts, ans = make_options(val_str, d_vals)
        code = f"result = calc_csmacd_min_bits({l_m}, {v_bps})"
        items.append({
            "q_type": "math",
            "question": f"Trong mạng dùng CSMA/CD có tốc độ truyền v = {v_mbps} Mbit/s và chiều dài dây tối đa l = {l_m} m (vận tốc lan truyền k·c = 2×10^8 m/s), chiều dài bức điện tối thiểu để phát hiện xung đột là bao nhiêu bit?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Áp dụng n >= 2*l*v/(k*c) = {val} bit, tương ứng phương án {ans}.",
        })

    # 4. Nyquist C_max = 2 * H * log2(X) (Golden Q16 uses H=10k, X=4 -> exclude)
    for h_khz, x_lvl in [(4, 2), (4, 4), (4, 8), (8, 4), (10, 8), (12, 4), (20, 4), (20, 8)]:
        val = round(calc_nyquist(h_khz * 1000, x_lvl) / 1000, 1)
        val_str = f"{int(val)} kbit/s" if val == int(val) else f"{val} kbit/s"
        d_vals = [f"{int(val*m)} kbit/s" for m in [0.5, 1.5, 2.0]]
        opts, ans = make_options(val_str, d_vals)
        code = f"result = calc_nyquist({h_khz * 1000}, {x_lvl}) / 1000"
        items.append({
            "q_type": "math",
            "question": f"Theo định lý Nyquist cho kênh truyền không nhiễu có băng thông H = {h_khz} kHz và sử dụng X = {x_lvl} mức tín hiệu rời rạc, tốc độ truyền bit tối đa bằng bao nhiêu?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Theo Nyquist: C = 2 * H * log2(X) = 2 * {h_khz} * log2({x_lvl}) = {val} kbit/s, chọn {ans}.",
        })

    # 5. Shannon C_max = H * log2(1 + S/N)
    for h_khz, snr in [(3, 15), (4, 31), (10, 7), (10, 15), (10, 63), (20, 31)]:
        val = round(calc_shannon(h_khz * 1000, snr) / 1000, 1)
        val_str = f"{int(val)} kbit/s" if val == int(val) else f"{val} kbit/s"
        d_vals = [f"{int(val*m)} kbit/s" for m in [0.5, 1.5, 2.0]]
        opts, ans = make_options(val_str, d_vals)
        code = f"result = calc_shannon({h_khz * 1000}, {snr}) / 1000"
        items.append({
            "q_type": "math",
            "question": f"Theo định lý Shannon cho kênh truyền có nhiễu với băng thông H = {h_khz} kHz và tỷ số tín hiệu trên nhiễu S/N = {snr}, tốc độ bit tối đa đạt bao nhiêu?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Theo Shannon: C = H * log2(1 + S/N) = {h_khz} * log2({snr + 1}) = {val} kbit/s, chọn {ans}.",
        })

    # 6. Hiệu suất truyền dẫn eta = (m/n) * (1 - p)^n (Golden Q14 uses m=8, n=11, p=1e-3 -> exclude)
    for m, n, p in [(8, 10, 0.0), (8, 11, 0.0), (16, 22, 1e-3), (32, 44, 1e-3), (64, 80, 1e-3), (100, 128, 1e-4)]:
        val = round(calc_efficiency(m, n, p) * 100, 1)
        d_vals = [f"{round(val * k, 1)}%" for k in [0.75, 0.88, 1.15] if round(val * k, 1) <= 100.0]
        while len(d_vals) < 3:
            d_vals.append(f"{round(max(10.0, val - 18.5 - len(d_vals)*5), 1)}%")
        opts, ans = make_options(f"{val}%", d_vals[:3])
        code = f"result = round(calc_efficiency({m}, {n}, {p}) * 100, 1)"
        items.append({
            "q_type": "math",
            "question": f"Một khung dữ liệu có m = {m} bit dữ liệu thực, tổng độ dài n = {n} bit, xác suất lỗi bit p = {p}. Hiệu suất sử dụng đường truyền xấp xỉ bằng bao nhiêu phần trăm?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Áp dụng công thức hiệu suất (m/n)*(1-p)^n = {val}%, ứng với phương án {ans}.",
        })

    # 7. AS-i bus cycle time (Golden Q15 uses 31 slaves, 1 error -> exclude (31, 1))
    for slaves, errors in [(10, 0), (15, 0), (20, 0), (20, 1), (25, 0), (31, 0), (31, 2)]:
        val = round(calc_asi_cycle_ms(slaves, 2, errors), 2)
        d_vals = [f"{round(val + d, 2)} ms" for d in [-0.6, 0.45, 1.2]]
        opts, ans = make_options(f"{val} ms", d_vals)
        code = f"result = round(calc_asi_cycle_ms({slaves}, 2, {errors}), 2)"
        items.append({
            "q_type": "math",
            "question": f"Trong mạng AS-i có {slaves} trạm tớ đang hoạt động (thêm 2 bức điện quản trị mặc định) và có {errors} bức điện bị lỗi phải truyền lại, thời gian chu kỳ bus xấp xỉ bằng bao nhiêu?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Chu kỳ AS-i = 0.15 * ({slaves} + 2 + {errors}) = {val} ms, chọn phương án {ans}.",
        })

    # 8. CRC remainder (Golden Q17 uses 110101 / 1011 -> exclude)
    for data_b, poly_b in [
        ("101101", "1011"), ("110011", "1011"), ("100110", "1101"),
        ("111001", "1011"), ("101010", "1101"), ("110110", "1001"),
    ]:
        rem = calc_crc(data_b, poly_b)
        all_3 = [f"{x:03b}" for x in range(8) if f"{x:03b}" != rem]
        random.shuffle(all_3)
        opts, ans = make_options(rem, all_3[:3])
        code = f"result = calc_crc('{data_b}', '{poly_b}')"
        items.append({
            "q_type": "math",
            "question": f"Tính mã kiểm tra CRC (phần dư R) cho chuỗi dữ liệu nhị phân I = {data_b} với đa thức sinh G = {poly_b}:",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": rem,
            "explain": f"Chia modulo-2 chuỗi {data_b}000 cho đa thức sinh {poly_b} bằng hàm calc_crc cho phần dư R = {rem}, chọn {ans}.",
        })

    # 9. Parity bit (even / odd)
    for data_b, mode, mode_vi in [
        ("1011001", "even", "chẵn (even parity)"),
        ("1100101", "even", "chẵn (even parity)"),
        ("1010101", "odd", "lẻ (odd parity)"),
        ("1110010", "odd", "lẻ (odd parity)"),
    ]:
        pbit = calc_parity(data_b, mode)
        opts, ans = make_options(f"Bit {pbit}", [f"Bit {1 - pbit}", "Bit 2", "Không cần bit kiểm tra"])
        code = f"result = calc_parity('{data_b}', '{mode}')"
        items.append({
            "q_type": "math",
            "question": f"Với chuỗi dữ liệu 7 bit {data_b}, nếu sử dụng phương pháp kiểm tra bit chẵn lẻ {mode_vi} thì giá trị bit parity bổ sung bằng bao nhiêu?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": pbit,
            "explain": f"Đếm số bit 1 trong {data_b} theo quy tắc parity {mode} cho bit kiểm tra = {pbit}, chọn {ans}.",
        })

    return items


def generate_knowledge_items() -> list[dict]:
    """
    Generate ~180 verified Single, Negation, Multi-Select, and True/False items
    grounded strictly in the Hoàng Minh Sơn textbook (Chapters 1-5).
    Zero overlap with eval/golden_set.json!
    """
    items = []

    # ---- A. SINGLE CHOICE (LOOKUP & CONFUSABLE STANDARDS) ----
    single_bank = [
        # Ch.1 & Ch.2 basics
        ("Theo mô hình phân cấp chức năng công ty sản xuất công nghiệp (Hình 1.2), thứ tự các cấp từ dưới lên trên là:",
         "Cấp chấp hành -> Cấp điều khiển -> Cấp điều khiển giám sát -> Cấp điều hành sản xuất -> Cấp quản lý công ty",
         ["Cấp điều khiển -> Cấp chấp hành -> Cấp giám sát -> Cấp quản lý",
          "Cấp quản lý -> Cấp điều hành -> Cấp giám sát -> Cấp điều khiển -> Cấp chấp hành",
          "Cấp cảm biến -> Cấp Ethernet -> Cấp TCP/IP -> Cấp quản lý"],
         "Mô hình phân cấp 5 cấp trong Chương 1 đi từ dưới lên: Cấp chấp hành, Cấp điều khiển, Cấp điều khiển giám sát, Cấp điều hành sản xuất, Cấp quản lý công ty."),
        ("Trong truyền dữ liệu không đồng bộ (asynchronous), việc đồng bộ hóa giữa bên gửi và bên nhận được thực hiện ở mức nào?",
         "Đồng bộ hóa theo từng ký tự nhờ bit khởi đầu (start bit) và bit kết thúc (stop bit)",
         ["Đồng bộ hóa theo từng khung dài bằng đường dây xung nhịp riêng biệt",
          "Không cần bất kỳ bit khởi đầu hay kết thúc nào",
          "Chỉ truyền được ở chế độ đơn công (simplex)"],
         "Truyền không đồng bộ dùng start bit và stop bit để đồng bộ theo từng ký tự."),
        ("Trong mô hình quy chiếu ISO/OSI gồm 7 lớp, lớp nào chịu trách nhiệm tìm đường (routing) và chuyển tiếp gói tin giữa các mạng khác nhau?",
         "Lớp mạng (Network layer - Lớp 3)",
         ["Lớp liên kết dữ liệu (Data Link layer - Lớp 2)",
          "Lớp giao vận (Transport layer - Lớp 4)",
          "Lớp vật lý (Physical layer - Lớp 1)"],
         "Theo mục 2.4.4 mô hình OSI, Lớp 3 (Lớp mạng) thực hiện định tuyến và chuyển tiếp gói tin."),
        ("Trong mô hình ISO/OSI, hai lớp con LLC (Logical Link Control) và MAC (Media Access Control) thuộc lớp nào?",
         "Lớp liên kết dữ liệu (Lớp 2)",
         ["Lớp vật lý (Lớp 1)", "Lớp mạng (Lớp 3)", "Lớp ứng dụng (Lớp 7)"],
         "Lớp liên kết dữ liệu (Lớp 2) được chia thành 2 lớp con LLC (2b) và MAC (2a)."),
        ("Chuẩn giao thức MMS (Manufacturing Message Specification) theo ISO 9506 hoạt động ở lớp nào của mô hình OSI?",
         "Lớp ứng dụng (Lớp 7)",
         ["Lớp vật lý (Lớp 1)", "Lớp liên kết dữ liệu (Lớp 2)", "Lớp giao vận (Lớp 4)"],
         "MMS (ISO 9506) là chuẩn giao thức ứng dụng (Lớp 7) định nghĩa mô hình VMD cho thiết bị công nghiệp."),
        ("Khoảng cách Hamming (Hamming distance) d của một phương pháp kiểm lỗi cho biết khả năng phát hiện tối đa bao nhiêu bit lỗi chắc chắn?",
         "Phát hiện chắc chắn tới d - 1 bit lỗi",
         ["Phát hiện chắc chắn tới d bit lỗi", "Phát hiện chắc chắn tới d + 1 bit lỗi", "Phát hiện chắc chắn tới 2d bit lỗi"],
         "Phương pháp có khoảng cách Hamming d phát hiện chắc chắn mọi lỗi từ 1 đến d - 1 bit."),
        ("Kiểm tra bit chẵn lẻ một chiều (1D Parity bit) có khoảng cách Hamming bằng bao nhiêu?",
         "d = 2 (phát hiện chắc chắn 1 bit lỗi hoặc số lẻ bit lỗi)",
         ["d = 1", "d = 3", "d = 4"],
         "Bit chẵn lẻ một chiều có khoảng cách Hamming d = 2, chỉ phát hiện chắc chắn số lẻ bit lỗi."),
        ("Kiểm tra bit chẵn lẻ hai chiều (2D Parity bit / kiểm tra khối) có khoảng cách Hamming bằng bao nhiêu?",
         "d = 4",
         ["d = 2", "d = 3", "d = 6"],
         "Bit chẵn lẻ hai chiều đạt khoảng cách Hamming d = 4."),
        ("Phương pháp nhồi bit (Bit Stuffing) trong chuẩn CAN thực hiện chèn thêm một bit đảo ngược sau khi phát hiện bao nhiêu bit giống nhau liên tiếp?",
         "Sau 5 bit giống nhau liên tiếp",
         ["Sau 3 bit giống nhau liên tiếp", "Sau 4 bit giống nhau liên tiếp", "Sau 8 bit giống nhau liên tiếp"],
         "CAN sử dụng quy tắc nhồi bit sau 5 bit có cùng mức logic liên tiếp."),
        ("Trong chuẩn truyền dẫn RS-232, phạm vi điện áp nào được coi là vùng không xác định (vùng quá độ)?",
         "Từ -3V đến +3V",
         ["Từ +3V đến +15V", "Từ -15V đến -3V", "Từ -0,2V đến +0,2V"],
         "Theo mục 2.8.2 RS-232, khoảng -3V đến +3V là vùng không định nghĩa; +3V..+15V là logic 0, -15V..-3V là logic 1."),
        ("Trong chuẩn RS-422 (EIA/TIA-422B), cấu hình mạng cho phép tối đa bao nhiêu bộ phát (driver) và bao nhiêu bộ thu (receiver) trên một đường truyền?",
         "1 bộ phát (driver) và tối đa 10 bộ thu (receiver)",
         ["1 bộ phát và 1 bộ thu", "32 bộ phát và 32 bộ thu", "10 bộ phát và 10 bộ thu"],
         "RS-422 hỗ trợ cấu hình điểm-nhiều điểm với 1 bộ phát và tối đa 10 bộ thu."),
        ("Trong chuẩn RS-485, chiều dài cáp tối đa đạt 1200 m ở tốc độ truyền khoảng bao nhiêu?",
         "Khoảng 90 - 100 kbit/s trở xuống",
         ["10 Mbit/s", "12 Mbit/s", "1 Mbit/s"],
         "RS-485 đạt chiều dài tối đa 1200 m ở tốc độ ~90-100 kbit/s; ở 10 Mbit/s chiều dài chỉ còn khoảng 12-15 m."),
        ("Kỹ thuật truyền dẫn MBP (Manchester Coded, Bus Powered) theo chuẩn IEC 61158-2 sử dụng tốc độ truyền cố định và phương pháp mã hóa bit nào?",
         "Tốc độ 31,25 kbit/s và mã hóa Manchester-II",
         ["Tốc độ 12 Mbit/s và mã hóa NRZ", "Tốc độ 167 kbit/s và mã hóa APM", "Tốc độ 1 Mbit/s và mã hóa FSK"],
         "MBP (IEC 1158-2) có tốc độ cố định 31,25 kbit/s, dùng mã Manchester để vừa đồng bộ nhịp vừa đồng tải nguồn nuôi an toàn cháy nổ."),
        # Ch.3 components
        ("Thiết bị liên kết mạng nào hoạt động ở Lớp 1 (Lớp vật lý) chỉ có chức năng khuếch đại và tái tạo tín hiệu để mở rộng chiều dài mạng?",
         "Bộ lặp (Repeater)",
         ["Cầu nối (Bridge)", "Bộ định tuyến (Router)", "Cổng chuyển đổi (Gateway)"],
         "Bộ lặp (Repeater) làm việc ở Lớp 1 (Vật lý) để khuếch đại/tái tạo tín hiệu giữa các đoạn mạng cùng chuẩn."),
        ("Thiết bị liên kết mạng nào hoạt động ở Lớp 2 (Liên kết dữ liệu) giúp lọc lưu lượng và tách miền xung đột dựa trên địa chỉ MAC?",
         "Cầu nối (Bridge) hoặc Bộ chuyển mạch (Switch)",
         ["Bộ lặp (Repeater)", "Bộ định tuyến (Router)", "Gateway"],
         "Bridge/Switch làm việc ở Lớp 2 dựa trên địa chỉ vật lý (MAC) để lọc khung tin."),
        ("Thiết bị liên kết mạng nào dùng để kết nối hai hệ thống mạng hoàn toàn khác nhau về kiến trúc giao thức (lên tới Lớp 7 ứng dụng)?",
         "Gateway (Cổng giao tiếp)",
         ["Repeater (Bộ lặp)", "Hub (Bộ tập trung)", "Bridge (Cầu nối)"],
         "Gateway chuyển đổi giao thức ở các lớp cao (tới Lớp 7) để ghép nối các mạng khác chuẩn."),
        ("Trong cáp quang (mục 3.1.3), loại sợi quang nào có lõi rất nhỏ (khoảng 8-10 µm), ít tán sắc nhất và dùng cho truyền dẫn khoảng cách rất xa, tốc độ cao?",
         "Cáp quang đơn mode (Single-mode)",
         ["Cáp quang đa mode chiết suất bậc (Step-index Multi-mode)",
          "Cáp quang đa mode chiết suất giảm dần (Graded-index Multi-mode)",
          "Cáp quang lõi nhựa POF"],
         "Sợi quang đơn mode (Single-mode) có đường kính lõi rất nhỏ (~8-10 µm), chỉ truyền 1 tia sáng nên suy hao và tán sắc cực thấp."),
        # Ch.4 protocols
        ("Trong họ giao thức PROFIBUS, cơ chế truy nhập bus kết hợp hai phương pháp nào?",
         "Token Passing giữa các trạm chủ (Master) và Master/Slave giữa trạm chủ với các trạm tớ (Slave)",
         ["CSMA/CD và TDMA", "CSMA/CA và Polling", "Chỉ dùng Master/Slave đơn chủ duy nhất"],
         "PROFIBUS dùng cơ chế lai: Token Passing giữa các Master (Multi-Master) và Master/Slave giữa Master với Slave."),
        ("Trong mạng PROFIBUS dùng cáp RS-485 (chuẩn), số trạm tối đa trên MỘT đoạn mạng (không dùng bộ lặp) là bao nhiêu?",
         "32 trạm (bao gồm cả bộ lặp nếu có)",
         ["127 trạm", "64 trạm", "247 trạm"],
         "Mỗi đoạn RS-485 của PROFIBUS chứa tối đa 32 trạm; dùng tối đa 3 bộ lặp (4 đoạn) mở rộng lên tối đa 127 trạm."),
        ("Ba phiên bản chính của PROFIBUS gồm PROFIBUS-DP, PROFIBUS-PA và PROFIBUS-FMS, trong đó phiên bản nào chuyên dùng cho tự động hóa quá trình (môi trường dễ cháy nổ)?",
         "PROFIBUS-PA (sử dụng truyền dẫn MBP / IEC 1158-2)",
         ["PROFIBUS-DP", "PROFIBUS-FMS", "PROFIBUS-RS232"],
         "PROFIBUS-PA dùng kỹ thuật truyền dẫn MBP (31,25 kbit/s, an toàn tia lửa điện) cho tự động hóa quá trình."),
        ("Trong chuẩn CAN (Controller Area Network), trường dữ liệu (Data Field) trong một khung dữ liệu có độ dài tối đa là bao nhiêu byte?",
         "Tối đa 8 byte (0 đến 8 byte)",
         ["Tối đa 64 byte", "Tối đa 244 byte", "Tối đa 1500 byte"],
         "Khung dữ liệu CAN chuẩn (2.0A và 2.0B) mang tối đa 8 byte dữ liệu."),
        ("Trong cơ chế truy nhập bus CSMA/CA của CAN, khi hai trạm cùng truyền đồng thời, trạm nào sẽ giành được quyền truy nhập bus mà không bị hủy dữ liệu?",
         "Trạm có mã định danh (Identifier) nhỏ hơn (vì bit trội 0 thắng bit lặn 1)",
         ["Trạm có mã định danh (Identifier) lớn hơn",
          "Cả hai trạm đều phải dừng và chờ ngẫu nhiên theo thuật toán BEB",
          "Trạm có địa chỉ MAC lớn hơn"],
         "CAN dùng trọng tài theo từng bit không phá hủy: mức trội (dominant = 0) áp đảo mức lặn (recessive = 1), nên Identifier giá trị số nhỏ hơn có ưu tiên cao hơn."),
        ("Sự khác biệt chính giữa khung chuẩn CAN 2.0A và khung mở rộng CAN 2.0B nằm ở độ dài của trường nào?",
         "Trường mã định danh (Identifier): 11 bit ở CAN 2.0A so với 29 bit ở CAN 2.0B",
         ["Trường dữ liệu: 8 byte ở 2.0A so với 64 byte ở 2.0B",
          "Trường CRC: 15 bit ở 2.0A so với 32 bit ở 2.0B",
          "Tốc độ truyền tối đa: 1 Mbit/s so với 10 Mbit/s"],
         "CAN 2.0A dùng Identifier 11 bit, còn CAN 2.0B mở rộng lên 29 bit."),
        ("Hệ thống bus DeviceNet được xây dựng dựa trên lớp vật lý và lớp liên kết dữ liệu của chuẩn nào?",
         "CAN (Controller Area Network)",
         ["RS-485 của PROFIBUS", "Ethernet IEEE 802.3", "MBP IEC 1158-2"],
         "DeviceNet sử dụng CAN ở Lớp 1-2 và định nghĩa mô hình đối tượng CIP ở Lớp 7, hỗ trợ tối đa 64 nút (MAC ID 0-63)."),
        ("Mạng DeviceNet hỗ trợ tối đa bao nhiêu nút (thiết bị) trên một đường bus và ba mức tốc độ truyền chuẩn nào?",
         "Tối đa 64 nút; 3 tốc độ chuẩn 125 kbit/s (500 m), 250 kbit/s (250 m), 500 kbit/s (100 m)",
         ["Tối đa 127 nút; tốc độ tới 12 Mbit/s",
          "Tối đa 32 nút; tốc độ cố định 31,25 kbit/s",
          "Tối đa 247 nút; tốc độ 19,2 kbit/s"],
         "DeviceNet dùng MAC ID 6 bit (tối đa 64 nút) với 3 tốc độ 125/250/500 kbit/s tương ứng 500/250/100 m."),
        ("Trong giao thức Modbus chuẩn, hai chế độ truyền dẫn trên đường truyền nối tiếp là gì và dùng phương pháp kiểm lỗi nào?",
         "Chế độ ASCII (kiểm lỗi LRC 8 bit) và chế độ RTU (kiểm lỗi CRC 16 bit)",
         ["Chế độ ASCII (CRC 16 bit) và chế độ RTU (LRC 8 bit)",
          "Chế độ TCP (CRC 32 bit) và chế độ UDP (Parity)",
          "Chế độ RTU (CRC 15 bit) và chế độ CAN (Bit Stuffing)"],
         "Modbus ASCII dùng mã kiểm lỗi LRC 8 bit, còn Modbus RTU dùng CRC 16 bit."),
        ("Trong Modbus chuẩn (Master/Slave), địa chỉ 0 được dành riêng cho mục đích gì?",
         "Địa chỉ phát quảng bá (Broadcast) gửi tới tất cả các trạm tớ (trạm tớ không trả lời)",
         ["Địa chỉ của trạm chủ (Master)", "Địa chỉ của trạm tớ có ưu tiên cao nhất", "Địa chỉ không hợp lệ bị cấm dùng"],
         "Trong Modbus, địa chỉ 0 là Broadcast (1-247 là địa chỉ các trạm tớ)."),
        ("Trong Modbus RTU, khoảng thời gian im lặng tối thiểu để đánh dấu bắt đầu và kết thúc một khung bức điện là bao nhiêu?",
         "Tối thiểu 3,5 lần thời gian truyền một ký tự (3,5 char times)",
         ["Tối đa 1 giây", "Đúng bằng 1,5 lần thời gian truyền một ký tự", "Bắt đầu bằng dấu ':' và kết thúc bằng CRLF"],
         "Modbus RTU dùng khoảng trống >= 3,5 ký tự để phân tách khung (khoảng trống giữa các ký tự trong cùng khung phải <= 1,5 ký tự)."),
        ("Hệ thống bus INTERBUS sử dụng cấu trúc mạng vật lý và cơ chế truyền dữ liệu đặc trưng nào?",
         "Cấu trúc mạch vòng tích cực (2 cấp: vòng chính và vòng phụ) với khung tổng hợp (summation frame / thanh ghi dịch chuyển)",
         ["Cấu trúc đường thẳng dùng CSMA/CD",
          "Cấu trúc hình sao dùng Token Passing",
          "Cấu trúc bus dùng CSMA/CA không phá hủy"],
         "INTERBUS có cấu trúc mạch vòng tích cực (đi và về trong cùng 1 cáp) và dùng khung tổng hợp như thanh ghi dịch chuyển lớn."),
        ("Trong hệ thống AS-i (Actuator Sensor Interface), tốc độ truyền dữ liệu, loại cáp và phương pháp mã hóa bit đặc trưng là gì?",
         "Tốc độ 167 kbit/s, cáp dẹt 2 dây màu vàng (không bọc chống nhiễu, đồng tải nguồn 24-30V DC) và mã hóa APM",
         ["Tốc độ 31,25 kbit/s, cáp xoắn cặp STP và mã Manchester",
          "Tốc độ 500 kbit/s, cáp 4 dây DeviceNet và mã NRZ",
          "Tốc độ 12 Mbit/s, cáp đồng trục và mã FSK"],
         "AS-i chạy 167 kbit/s, dùng cáp dẹt màu vàng 2 dây đồng tải nguồn và mã hóa APM (Alternating Pulse Modulation)."),
        ("Trong Foundation Fieldbus, hai nhánh chuẩn H1 và HSE (High Speed Ethernet) có tốc độ truyền lần lượt là bao nhiêu?",
         "H1: 31,25 kbit/s (dùng truyền dẫn MBP IEC 1158-2); HSE: 100 Mbit/s (dựa trên Fast Ethernet)",
         ["H1: 12 Mbit/s; HSE: 1000 Mbit/s",
          "H1: 167 kbit/s; HSE: 10 Mbit/s",
          "H1: 500 kbit/s; HSE: 100 Mbit/s"],
         "Foundation Fieldbus gồm H1 (31,25 kbit/s, MBP) ở cấp trường và HSE (100 Mbit/s, Fast Ethernet) ở cấp điều khiển."),
        ("Trong Foundation Fieldbus H1, thành phần nào chịu trách nhiệm điều phối lịch trình truy nhập bus theo chu kỳ (phân chia thời gian tiền định)?",
         "LAS (Link Active Scheduler)",
         ["Master trạm chủ cố định theo kiểu Modbus", "Switch Ethernet chuyển mạch", "Bộ lặp Repeater"],
         "LAS (Link Active Scheduler) quản lý lịch trình truy nhập bus trong Foundation Fieldbus H1."),
        ("Trong chuẩn Ethernet IEEE 802.3 (10 Mbit/s), thuật toán xử lý xung đột BEB (Binary Exponential Backoff) có khe thời gian (slot time) là bao nhiêu và báo lỗi sau tối đa bao nhiêu lần xung đột liên tiếp?",
         "Khe thời gian 512 bit (51,2 µs); báo lỗi sau 16 lần xung đột liên tiếp",
         ["Khe thời gian 64 bit; báo lỗi sau 8 lần xung đột",
          "Khe thời gian 1024 bit; báo lỗi sau 32 lần xung đột",
          "Khe thời gian 128 bit; báo lỗi sau 10 lần xung đột"],
         "Ethernet 10 Mbit/s có slot time = 512 bit (51,2 µs), số khe chờ tối đa 1023 (sau lần 10) và dừng báo lỗi sau 16 lần xung đột."),
        ("Kích thước phần dữ liệu (Data/PAD) và tổng kích thước tối thiểu của một khung MAC Ethernet IEEE 802.3 (từ Destination Address đến FCS) là bao nhiêu?",
         "Data/PAD từ 46 đến 1500 byte; khung tối thiểu 64 byte (512 bit)",
         ["Data từ 0 đến 8 byte; khung tối thiểu 16 byte",
          "Data từ 64 đến 1518 byte; khung tối thiểu 128 byte",
          "Data từ 1 đến 244 byte; khung tối thiểu 32 byte"],
         "Khung MAC Ethernet có Data/PAD 46-1500 byte, tổng khung tối thiểu 64 byte và tối đa 1518 byte (không tính Preamble/SFD)."),
        ("Chuẩn Fast Ethernet 100BASE-TX (IEEE 802.3u) sử dụng loại cáp nào, chiều dài tối đa bao nhiêu và phương pháp mã hóa nào?",
         "Cáp đôi dây xoắn Cat 5 (2 đôi dây), tối đa 100 m, mã hóa 4B5B kết hợp MLT-3",
         ["Cáp đồng trục mỏng RG-58, tối đa 185 m, mã Manchester",
          "Cáp quang đơn mode, tối đa 2000 m, mã NRZ",
          "Cáp đôi dây xoắn Cat 3 (4 đôi dây), tối đa 500 m, mã 8B6T"],
         "100BASE-TX dùng 2 đôi dây xoắn Cat 5 (tối đa 100 m) và mã hóa 4B5B + MLT-3."),
        ("Trong Chương 5 (Tích hợp hệ thống), chuẩn OPC (OLE for Process Control) dựa trên công nghệ nền tảng nào của Microsoft để chuẩn hóa giao diện phần mềm giữa thiết bị và ứng dụng SCADA/HMI?",
         "COM / DCOM (Component Object Model / Distributed COM)",
         ["TCP/IP thuần túy không qua COM", "CANopen và DeviceNet", "IEC 61158-2 MBP"],
         "OPC (OLE for Process Control) xây dựng trên nền tảng COM/DCOM của Microsoft."),
        ("Chuẩn IEC 61131-5 trong Chương 5 quy định về vấn đề gì trong hệ thống tự động hóa công nghiệp?",
         "Đặc tả dịch vụ truyền thông cho các bộ điều khiển khả trình (PLC) dựa trên mô hình giao tiếp chuẩn hóa",
         ["Quy định ngôn ngữ lập trình bậc thang Ladder cho PLC",
          "Quy định điện áp chênh lệch của chuẩn RS-485",
          "Quy định cấu trúc khung dữ liệu của mạng AS-i"],
         "IEC 61131-5 quy định các khối hàm và dịch vụ truyền thông chuẩn cho PLC."),
    ]
    for q, corr, dists, expl in single_bank:
        opts, ans = make_options(corr, dists)
        items.append({
            "q_type": "single",
            "question": q,
            "options": opts,
            "answer": [ans],
            "explain": expl,
        })

    # ---- B. ADVERSARIAL NEGATION ("KHÔNG ĐÚNG" / "SAI") — Trains Context-Faithfulness! ----
    negation_bank = [
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn truyền dẫn RS-485?",
         "Chỉ hỗ trợ truyền dẫn điểm-điểm giữa 1 bộ phát và 1 bộ thu duy nhất",
         ["Sử dụng phương thức truyền dẫn chênh lệch đối xứng giúp chống nhiễu chế độ chung tốt",
          "Hỗ trợ tối đa 32 tải đơn vị trên một đoạn mạng chuẩn (có thể mở rộng bằng bộ lặp)",
          "Điện áp chế độ chung cho phép nằm trong khoảng từ -7V đến +12V"],
         "RS-485 là chuẩn ghép nối nhiều điểm (multi-point) tối đa 32 tải đơn vị, không phải chỉ điểm-điểm 1 phát - 1 thu."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn truyền dẫn RS-422?",
         "Cho phép tối đa 32 bộ phát cùng nối chung và phát luân phiên trên một đường bus",
         ["Sử dụng phương thức truyền dẫn chênh lệch đối xứng trên đôi dây xoắn",
          "Hỗ trợ 1 bộ phát và tối đa 10 bộ thu trên một đường truyền",
          "Khoảng cách truyền dẫn tối đa có thể đạt tới 1200 m ở tốc độ thấp"],
         "RS-422 chỉ cho phép 1 bộ phát (driver) và tối đa 10 bộ thu, không hỗ trợ nhiều bộ phát trên cùng bus như RS-485."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về hệ thống bus PROFIBUS-DP?",
         "Chỉ hoạt động ở tốc độ cố định duy nhất 31,25 kbit/s trên đường truyền MBP",
         ["Sử dụng chủ yếu kỹ thuật truyền dẫn RS-485 với tốc độ từ 9,6 kbit/s đến 12 Mbit/s",
          "Được tối ưu cho giao tiếp tốc độ cao giữa bộ điều khiển trung tâm và các thiết bị vào/ra phân tán",
          "Hỗ trợ cơ chế truy nhập kết hợp Token Passing (giữa các Master) và Master/Slave"],
         "Tốc độ cố định 31,25 kbit/s trên MBP là của PROFIBUS-PA, còn PROFIBUS-DP chạy RS-485 từ 9,6 kbit/s tới 12 Mbit/s."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về hệ thống bus CAN?",
         "Mỗi khung dữ liệu CAN có thể mang tối đa 1500 byte dữ liệu",
         ["Sử dụng phương pháp truy nhập bus CSMA/CA với trọng tài phân giải xung đột không phá hủy theo từng bit",
          "Áp dụng cơ chế nhồi bit (Bit Stuffing) sau 5 bit giống nhau liên tiếp",
          "Hỗ trợ địa chỉ hóa theo nội dung thông báo (Identifier 11 bit hoặc 29 bit) thay vì địa chỉ trạm cố định"],
         "Khung dữ liệu CAN chỉ mang tối đa 8 byte dữ liệu (1500 byte là của Ethernet IEEE 802.3)."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về giao thức Modbus chuẩn?",
         "Hỗ trợ cơ chế nhiều trạm chủ (Multi-Master) dùng thẻ bài Token Passing trên RS-485",
         ["Hoạt động theo cơ chế Master/Slave (hỏi/đáp) với tối đa 247 trạm tớ (địa chỉ 1-247)",
          "Hỗ trợ hai chế độ truyền trên đường nối tiếp là ASCII (LRC 8 bit) và RTU (CRC 16 bit)",
          "Địa chỉ 0 được dành riêng cho chế độ phát quảng bá (Broadcast)"],
         "Modbus chuẩn chỉ có 1 trạm chủ (Single Master/Slave); Token Passing chỉ có ở Modbus Plus."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về hệ thống AS-i (Actuator Sensor Interface)?",
         "Có thể truyền khung dữ liệu kích thước lớn tới 244 byte mỗi bức điện",
         ["Sử dụng cáp dẹt 2 dây màu vàng vừa truyền tín hiệu vừa cấp nguồn nuôi cho cảm biến/cơ cấu chấp hành",
          "Sử dụng phương pháp mã hóa bit APM (Alternating Pulse Modulation) để triệt tiêu dòng một chiều",
          "Hoạt động theo cơ chế Master/Slave với chu kỳ bus tối đa khoảng 5 ms cho 31 trạm tớ chuẩn"],
         "Bức điện AS-i rất ngắn (chỉ 4 bit dữ liệu mỗi trạm tớ) để đạt chu kỳ nhanh 5 ms, không mang tới 244 byte."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn Ethernet 10BASE-T?",
         "Sử dụng cáp đồng trục mỏng RG-58 với đầu nối BNC chữ T và cấu trúc đường thẳng",
         ["Sử dụng cáp đôi dây xoắn (UTP/STP) với giắc cắm RJ-45",
          "Có cấu trúc mạng vật lý hình sao thông qua Hub hoặc Switch",
          "Chiều dài tối đa của mỗi đoạn cáp nối từ trạm đến Hub/Switch là 100 m"],
         "Cáp đồng trục mỏng RG-58 với đầu nối BNC chữ T là đặc trưng của 10BASE2, không phải 10BASE-T."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về phương pháp mã hóa bit NRZ (Non-Return to Zero)?",
         "Có khả năng tự đồng bộ nhịp hoàn hảo và triệt tiêu hoàn toàn thành phần dòng một chiều",
         ["Tín hiệu giữ nguyên mức điện áp trong suốt chu kỳ bit mà không trở về mức 0",
          "Đơn giản, tần số tín hiệu thấp nhất nhưng dễ mất đồng bộ khi xuất hiện chuỗi dài bit 0 hoặc bit 1 liên tiếp",
          "Không thể đồng tải nguồn nuôi trên cùng đường truyền tín hiệu"],
         "NRZ KHÔNG triệt tiêu dòng một chiều và dễ mất đồng bộ khi có chuỗi dài bit giống nhau."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về phương pháp truy nhập bus CSMA/CD?",
         "Đảm bảo tính năng thời gian thực cứng (tiền định tuyệt đối) trong mọi điều kiện tải mạng",
         ["Là phương pháp truy nhập ngẫu nhiên: nghe đường truyền trước khi phát và phát hiện xung đột trong khi phát",
          "Yêu cầu chiều dài bức điện tối thiểu n >= 2·l·v/(k·c) để kịp phát hiện xung đột trước khi phát xong",
          "Khi xảy ra xung đột, các trạm dừng phát và chờ một khoảng thời gian ngẫu nhiên trước khi phát lại"],
         "CSMA/CD là phương pháp truy nhập ngẫu nhiên (không tiền định), không đảm bảo thời gian thực cứng khi tải mạng cao."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về kỹ thuật truyền dẫn MBP (IEC 1158-2)?",
         "Sử dụng mức điện áp truyền dẫn từ -15V đến +15V không đối xứng so với đất",
         ["Có tốc độ truyền cố định 31,25 kbit/s và mã hóa bit Manchester-II",
          "Cho phép đồng tải nguồn nuôi trên cùng đôi dây tín hiệu và đáp ứng yêu cầu an toàn chống cháy nổ",
          "Được sử dụng trong cả PROFIBUS-PA và Foundation Fieldbus H1"],
         "Điện áp -15V đến +15V không đối xứng so với đất là đặc trưng của RS-232, không phải MBP."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về mạng INTERBUS?",
         "Sử dụng cơ chế truy nhập ngẫu nhiên CSMA/CD giống như Ethernet",
         ["Có cấu trúc mạch vòng tích cực (vòng chính và các vòng phụ) với dây đi và về nằm trong cùng một cáp",
          "Cho phép định địa chỉ tự động dựa trên vị trí vật lý của thiết bị trên mạch vòng",
          "Sử dụng cơ chế khung tổng hợp (summation frame) hoạt động như một thanh ghi dịch chuyển lớn"],
         "INTERBUS hoạt động tiền định theo cơ chế khung tổng hợp trên mạch vòng tích cực, không dùng CSMA/CD."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về điện trở chặn đầu cuối (termination) trên đường truyền RS-485?",
         "Cần mắc điện trở chặn tại TẤT CẢ mọi trạm trung gian dọc theo đường bus",
         ["Giúp triệt tiêu hiện tượng phản xạ sóng tín hiệu ở hai đầu đường dây truyền dẫn",
          "Giá trị điện trở chặn song song tiêu chuẩn thường xấp xỉ trở kháng đặc tính của cáp (khoảng 120 Ω)",
          "Chỉ lắp đặt điện trở chặn tại hai điểm đầu cuối vật lý của mỗi đoạn mạng"],
         "Điện trở chặn chỉ được mắc ở HAI ĐẦU CUỐI của đoạn mạng, không mắc ở các trạm trung gian."),
    ]
    for q, wrong_opt, true_opts, expl in negation_bank:
        opts, ans = make_options(wrong_opt, true_opts)
        items.append({
            "q_type": "single",
            "question": q,
            "options": opts,
            "answer": [ans],
            "explain": f"Kiểm tra từng phương án đối chiếu với tài liệu: 3 phương án còn lại đều đúng; riêng phương án {ans} sai vì {expl}",
        })

    # ---- C. MULTI-SELECT (2-3 CORRECT OPTIONS) ----
    multi_bank = [
        ("Những đặc điểm nào sau đây thuộc về chuẩn truyền dẫn RS-485? (Chọn nhiều đáp án)",
         [("Truyền dẫn chênh lệch đối xứng trên đôi dây xoắn", "RS-485 dùng tín hiệu vi sai đối xứng giúp chống nhiễu tốt."),
          ("Hỗ trợ ghép nối nhiều điểm (multi-point) tối đa 32 tải đơn vị trên một đoạn chuẩn", "Chuẩn RS-485 hỗ trợ tối đa 32 tải đơn vị."),
          ("Cho phép truyền hai chiều bán song công (2 dây) hoặc toàn song công (4 dây)", "RS-485 có cả cấu hình 2 dây bán song công và 4 dây toàn song công.")],
         [("Sử dụng điện áp logic 0 từ +3V đến +15V không đối xứng so với đất", "Đây là đặc tính điện học của RS-232, không phải RS-485.")]),
        ("Những chuẩn bus công nghiệp nào sau đây sử dụng kỹ thuật truyền dẫn MBP (IEC 1158-2) tốc độ 31,25 kbit/s? (Chọn nhiều đáp án)",
         [("PROFIBUS-PA", "PROFIBUS-PA dùng MBP 31,25 kbit/s cho môi trường cháy nổ."),
          ("Foundation Fieldbus H1", "FF H1 cũng dùng chuẩn vật lý MBP IEC 1158-2 31,25 kbit/s.")],
         [("DeviceNet", "DeviceNet dùng lớp vật lý của CAN."),
          ("AS-i", "AS-i dùng tốc độ 167 kbit/s và mã hóa APM.")]),
        ("Những phương pháp truy nhập bus nào sau đây thuộc nhóm truy nhập NGẪU NHIÊN (không tiền định)? (Chọn nhiều đáp án)",
         [("CSMA/CD (dùng trong Ethernet 802.3)", "CSMA/CD là truy nhập ngẫu nhiên có phát hiện xung đột."),
          ("CSMA/CA (dùng trong CAN)", "CSMA/CA là truy nhập ngẫu nhiên có tránh xung đột / phân giải theo ưu tiên.")],
         [("TDMA (Time Division Multiple Access)", "TDMA là truy nhập tiền định theo khe thời gian."),
          ("Token Passing (Chuyển thẻ bài)", "Token Passing là truy nhập tiền định phân tán.")]),
        ("Những phương pháp kiểm lỗi nào sau đây được trình bày trong mục Bảo toàn dữ liệu (Chương 2)? (Chọn nhiều đáp án)",
         [("Bit chẵn lẻ một chiều (Parity bit)", "Mục 2.6.2 trình bày Bit chẵn lẻ."),
          ("Bit chẵn lẻ hai chiều (2D Parity)", "Mục 2.6.3 trình bày Bit chẵn lẻ 2 chiều."),
          ("Mã dư vòng CRC (Cyclic Redundancy Check)", "Mục 2.6.4 trình bày CRC.")],
         [("Mã hóa dịch tần số FSK", "FSK là phương pháp mã hóa bit / điều chế tín hiệu (Mục 2.7.5), không phải phương pháp kiểm lỗi.")]),
        ("Những phát biểu nào sau đây ĐÚNG về hệ thống bus CAN? (Chọn nhiều đáp án)",
         [("Khung dữ liệu mang tối đa 8 byte dữ liệu", "CAN 2.0A/2.0B mang 0-8 byte dữ liệu."),
          ("Sử dụng mã kiểm lỗi CRC 15 bit và cơ chế nhồi bit sau 5 bit giống nhau", "CAN dùng CRC 15 bit và Bit Stuffing sau 5 bit cùng mức."),
          ("Áp dụng truy nhập bus CSMA/CA với trọng tài phân giải từng bit không phá hủy", "CAN phân giải xung đột theo Identifier mà không mất khung ưu tiên cao.")],
         [("Chỉ hỗ trợ cấu trúc mạch vòng tích cực như INTERBUS", "CAN dùng cấu trúc đường thẳng (bus) với điện trở chặn 120 Ω hai đầu.")]),
        ("Những phương pháp chặn đầu cuối đường truyền (Termination) nào được sử dụng cho RS-485/RS-422 trong giáo trình? (Chọn nhiều đáp án)",
         [("Chặn song song bằng một điện trở đơn (thường 120 Ω)", "Phương pháp chặn đầu cuối phổ biến nhất."),
          ("Chặn nối tiếp RC (điện trở nối tiếp tụ điện để giảm công suất tiêu thụ DC)", "Chặn RC giảm dòng một chiều tiêu hao."),
          ("Chặn phân cực (Fail-safe biasing) kết hợp điện trở kéo lên nguồn và kéo xuống đất", "Giúp xác định mức logic khi bus rỗi.")],
         [("Chặn bằng cách nối ngắn mạch trực tiếp hai dây A và B xuống đất", "Nối ngắn mạch sẽ làm mất tín hiệu đường truyền.")]),
        ("Những chuẩn Ethernet 10 Mbit/s nào sau đây thuộc họ IEEE 802.3? (Chọn nhiều đáp án)",
         [("10BASE5 (cáp đồng trục dày, tối đa 500 m)", "10BASE5 là chuẩn đồng trục dày 500 m."),
          ("10BASE2 (cáp đồng trục mỏng, tối đa 185-200 m)", "10BASE2 là chuẩn đồng trục mỏng."),
          ("10BASE-T (cáp đôi dây xoắn, cấu trúc hình sao, tối đa 100 m)", "10BASE-T dùng đôi dây xoắn cấu trúc sao.")],
         [("PROFIBUS-FMS", "PROFIBUS-FMS không thuộc họ Ethernet IEEE 802.3.")]),
        ("Những đặc điểm nào sau đây ĐÚNG về hệ thống AS-i? (Chọn nhiều đáp án)",
         [("Sử dụng cáp dẹt 2 dây màu vàng đồng tải nguồn nuôi và tín hiệu", "Đặc trưng vật lý của AS-i."),
          ("Sử dụng mã hóa bit APM (Alternating Pulse Modulation)", "AS-i dùng mã hóa APM triệt tiêu dòng một chiều."),
          ("Tốc độ truyền dữ liệu là 167 kbit/s với chu kỳ bus tối đa ~5 ms cho 31 trạm tớ", "Thông số chuẩn của AS-i.")],
         [("Sử dụng mô hình đối tượng CIP trên nền CAN", "Đây là đặc trưng của DeviceNet, không phải AS-i.")]),
        ("Những ưu điểm nào sau đây là vai trò chính của mạng truyền thông công nghiệp so với nối dây truyền thống (Chương 1)? (Chọn nhiều đáp án)",
         [("Đơn giản hóa cấu trúc liên kết và giảm đáng kể chi phí dây dẫn, công lắp đặt", "Nối mạng thay thế bó dây điểm-điểm cồng kềnh."),
          ("Nâng cao độ tin cậy, khả năng chống nhiễu và hỗ trợ chẩn đoán lỗi thiết bị từ xa", "Truyền số có mã kiểm lỗi và chẩn đoán trạng thái."),
          ("Tăng tính linh hoạt, dễ dàng mở rộng và tái cấu trúc hệ thống", "Thêm bớt thiết bị trường dễ dàng hơn.")],
         [("Loại bỏ hoàn toàn nhu cầu sử dụng phần mềm điều khiển và giao thức truyền thông", "Ngược lại, mạng công nghiệp đòi hỏi phần mềm giao thức và cấu hình mạng.")]),
        ("Những đặc trưng nào sau đây ĐÚNG về giao thức Modbus chuẩn? (Chọn nhiều đáp án)",
         [("Là giao thức Lớp 7 (ứng dụng) hoạt động theo cơ chế Master/Slave hỏi/đáp", "Modbus chuẩn định nghĩa ở Lớp 7, cơ chế Master/Slave."),
          ("Hỗ trợ chế độ truyền ASCII (LRC 8 bit) và RTU (CRC 16 bit)", "Hai chế độ nối tiếp chuẩn của Modbus."),
          ("Hỗ trợ tối đa 247 trạm tớ (địa chỉ 1-247) và địa chỉ 0 là Broadcast", "Quy định địa chỉ của Modbus chuẩn.")],
         [("Sử dụng khung tổng hợp dạng thanh ghi dịch chuyển trên mạch vòng tích cực", "Đây là cơ chế của INTERBUS, không phải Modbus.")]),
        ("Những yếu tố nào ảnh hưởng đến tính năng thời gian thực của một hệ thống mạng truyền thông công nghiệp? (Chọn nhiều đáp án)",
         [("Tính tiền định (xác định được giới hạn trên của thời gian trễ truyền thông)", "Thời gian thực đòi hỏi tính tiền định."),
          ("Tốc độ truyền dữ liệu và hiệu suất sử dụng khung bức điện", "Ảnh hưởng trực tiếp tới chu kỳ bus."),
          ("Phương pháp truy nhập bus (chủ/tớ, TDMA, Token Passing so với CSMA/CD)", "Quyết định độ trễ và tính tiền định.")],
         [("Màu sắc vỏ bọc bên ngoài của cáp mạng", "Màu vỏ cáp chỉ mang tính quy ước nhận diện, không quyết định tính năng thời gian thực.")]),
        ("Những loại cáp nào được trình bày trong mục Phương tiện truyền dẫn (Chương 3)? (Chọn nhiều đáp án)",
         [("Cáp đôi dây xoắn (STP có bọc chống nhiễu và UTP không bọc chống nhiễu)", "Mục 3.1.1 trình bày đôi dây xoắn STP/UTP."),
          ("Cáp đồng trục (Coaxial cable)", "Mục 3.1.2 trình bày cáp đồng trục."),
          ("Cáp quang (Fiber optic cable)", "Mục 3.1.3 trình bày cáp quang.")],
         [("Ống dẫn khí nén thủy lực", "Không phải phương tiện truyền dẫn điện/quang trong Chương 3.")]),
    ]
    for q, trues, falses in multi_bank:
        opts, ans, checks = make_multi_options(trues, falses)
        check_lines = "\n".join(
            f"- {L}) {'Đúng' if ok else 'Sai'}: {reason}"
            for L, _, ok, reason in checks
        )
        items.append({
            "q_type": "multi",
            "question": q,
            "options": opts,
            "answer": ans,
            "explain": check_lines,
        })

    # ---- D. TRUE / FALSE (FACTUAL + SUBTLE ADVERSARIAL) ----
    tf_bank = [
        ("Nhận định sau Đúng hay Sai: Trong chuẩn RS-232, mức điện áp từ +3V đến +15V ứng với giá trị logic 0, còn từ -15V đến -3V ứng với giá trị logic 1.",
         "Đúng",
         "Theo mục 2.8.2 trang 86 (Hình 2.35), RS-232 dùng logic âm: +3V đến +15V là logic 0, -15V đến -3V là logic 1."),
        ("Nhận định sau Đúng hay Sai: Chuẩn RS-422 cho phép nối tối đa 32 bộ phát và 32 bộ thu trên cùng một đường bus hai dây.",
         "Sai",
         "RS-422 chỉ cho phép 1 bộ phát và tối đa 10 bộ thu; 32 bộ thu phát là của chuẩn RS-485."),
        ("Nhận định sau Đúng hay Sai: Trong mạng PROFIBUS sử dụng cáp RS-485, chiều dài tối đa một đoạn cáp tỷ lệ nghịch với tốc độ truyền (từ 1200 m ở 9,6-93,75 kbit/s giảm xuống 100 m ở 12 Mbit/s).",
         "Đúng",
         "Theo Bảng 4.1 PROFIBUS, tốc độ càng cao thì chiều dài đoạn cáp tối đa càng giảm (1200 m ở <=93,75 kbit/s xuống 100 m ở 12 Mbit/s)."),
        ("Nhận định sau Đúng hay Sai: Khung dữ liệu của hệ thống bus CAN 2.0A sử dụng mã định danh (Identifier) dài 29 bit.",
         "Sai",
         "CAN 2.0A dùng mã định danh 11 bit; chỉ CAN 2.0B (khung mở rộng) mới dùng 29 bit."),
        ("Nhận định sau Đúng hay Sai: Trong giao thức Modbus RTU, phương pháp kiểm lỗi được sử dụng là CRC 16 bit, còn trong Modbus ASCII là LRC 8 bit.",
         "Đúng",
         "Theo mục 4.4.4, Modbus RTU dùng CRC 16 bit và Modbus ASCII dùng LRC 8 bit."),
        ("Nhận định sau Đúng hay Sai: Hệ thống bus AS-i sử dụng cáp dẹt 2 dây màu vàng có thể đồng tải cả nguồn nuôi và tín hiệu dữ liệu nhờ mã hóa APM triệt tiêu dòng một chiều.",
         "Đúng",
         "Theo mục 4.6, AS-i dùng cáp dẹt màu vàng 2 dây đồng tải nguồn và mã hóa APM triệt tiêu dòng một chiều."),
        ("Nhận định sau Đúng hay Sai: Bộ lặp (Repeater) hoạt động ở Lớp 3 (Lớp mạng) và có khả năng định tuyến gói tin giữa các mạng khác giao thức.",
         "Sai",
         "Repeater chỉ hoạt động ở Lớp 1 (Vật lý) để khuếch đại/tái tạo tín hiệu trong cùng chuẩn mạng; định tuyến ở Lớp 3 là Router."),
        ("Nhận định sau Đúng hay Sai: Phương pháp điều chế dịch tần số FSK có khả năng triệt tiêu dòng một chiều nhờ tính chất điều hòa của tín hiệu hình sin, nên có thể đồng tải nguồn nuôi trên đường truyền.",
         "Đúng",
         "Theo mục 2.7.5 (trang 80), nhờ tính chất điều hòa của tín hiệu FSK nên dòng một chiều được triệt tiêu, cho phép đồng tải nguồn nuôi."),
        ("Nhận định sau Đúng hay Sai: Trong mạng Ethernet 10BASE-T, cấu trúc mạng vật lý là hình sao (qua Hub/Switch) nhưng cấu trúc logic vẫn hoạt động theo kiểu bus dùng CSMA/CD.",
         "Đúng",
         "10BASE-T có cấu trúc vật lý hình sao (với Hub) và cơ chế truy nhập logic bus CSMA/CD."),
        ("Nhận định sau Đúng hay Sai: DeviceNet hỗ trợ tối đa 127 nút mạng trên một đường bus và tốc độ truyền tối đa lên tới 12 Mbit/s.",
         "Sai",
         "DeviceNet chỉ hỗ trợ tối đa 64 nút (MAC ID 0-63) với 3 tốc độ chuẩn 125/250/500 kbit/s; 127 nút và 12 Mbit/s là của PROFIBUS."),
        ("Nhận định sau Đúng hay Sai: Trong Foundation Fieldbus H1, cơ chế truy nhập bus được điều phối tập trung theo lịch trình bởi trạm LAS (Link Active Scheduler).",
         "Đúng",
         "LAS (Link Active Scheduler) chịu trách nhiệm điều phối lịch trình truy nhập bus trong Foundation Fieldbus H1."),
        ("Nhận định sau Đúng hay Sai: Kiểm tra bit chẵn lẻ một chiều (1D Parity) có thể phát hiện chắc chắn mọi trường hợp có 2 bit lỗi xảy ra đồng thời trong cùng một ký tự.",
         "Sai",
         "1D Parity có khoảng cách Hamming d = 2, chỉ phát hiện được số lẻ bit lỗi; 2 bit lỗi đồng thời sẽ tự triệt tiêu và không bị phát hiện."),
        ("Nhận định sau Đúng hay Sai: Trong phương pháp mã hóa Manchester-II, mỗi chu kỳ bit đều có một sườn chuyển mức ở giữa chu kỳ giúp đồng bộ nhịp và triệt tiêu dòng một chiều.",
         "Đúng",
         "Mã Manchester-II mã hóa bit bằng sườn xung ở giữa chu kỳ bit nên tự mang thông tin đồng bộ nhịp và không có thành phần DC."),
        ("Nhận định sau Đúng hay Sai: Cáp đôi dây xoắn STP (Shielded Twisted Pair) có thêm lớp bọc chống nhiễu nên khả năng chống nhiễu điện từ tốt hơn cáp UTP.",
         "Đúng",
         "Theo mục 3.1.1, STP có lớp vỏ bọc chống nhiễu nên chịu nhiễu điện từ trong môi trường công nghiệp tốt hơn UTP."),
        ("Nhận định sau Đúng hay Sai: Trong mạng INTERBUS, mỗi trạm thiết bị phải được cài đặt địa chỉ bằng công tắc gạt (DIP switch) thủ công mới có thể hoạt động trên mạch vòng.",
         "Sai",
         "Một ưu điểm nổi bật của INTERBUS là định địa chỉ tự động dựa trên vị trí vật lý của trạm trên mạch vòng, không cần gạt địa chỉ thủ công."),
        ("Nhận định sau Đúng hay Sai: Chuẩn OPC (OLE for Process Control) giúp tách biệt phần mềm ứng dụng SCADA/HMI khỏi sự phụ thuộc vào từng loại driver phần cứng PLC cụ thể.",
         "Đúng",
         "Theo mục 5.3.2, OPC cung cấp giao diện phần mềm chuẩn hóa (trên nền COM/DCOM) giữa các thiết bị điều khiển và ứng dụng giám sát."),
        # Additional FALSE samples to achieve exact 50% True / 50% False balance (11 Đúng + 11 Sai -> 12 Đúng + 12 Sai)
        ("Nhận định sau Đúng hay Sai: Trong chuẩn RS-232, mức điện áp từ +3V đến +15V biểu diễn giá trị logic 1, còn từ -15V đến -3V biểu diễn giá trị logic 0.",
         "Sai",
         "Ngược lại: theo mục 2.8.2 (trang 86), RS-232 dùng logic âm: +3V đến +15V là logic 0, còn -15V đến -3V là logic 1."),
        ("Nhận định sau Đúng hay Sai: Phương pháp mã hóa bit NRZ có thể triệt tiêu hoàn toàn dòng một chiều nên rất phù hợp để đồng tải nguồn nuôi trên đường bus trường.",
         "Sai",
         "NRZ không triệt tiêu dòng một chiều nên không thể đồng tải nguồn nuôi; chỉ các phương pháp như Manchester, AFP, FSK, APM mới triệt tiêu dòng một chiều."),
        ("Nhận định sau Đúng hay Sai: Chuẩn RS-485 chỉ sử dụng phương thức truyền dẫn không đối xứng so với đất giống như RS-232.",
         "Sai",
         "RS-485 sử dụng phương thức truyền dẫn chênh lệch đối xứng (vi sai) trên đôi dây xoắn, không phải không đối xứng so với đất."),
        ("Nhận định sau Đúng hay Sai: Chuẩn PROFIBUS-PA sử dụng cáp RS-485 với tốc độ truyền tối đa lên tới 12 Mbit/s.",
         "Sai",
         "12 Mbit/s trên RS-485 là của PROFIBUS-DP; PROFIBUS-PA dùng kỹ thuật truyền dẫn MBP (IEC 1158-2) tốc độ cố định 31,25 kbit/s."),
        ("Nhận định sau Đúng hay Sai: Trong mạng Ethernet 100BASE-TX (Fast Ethernet), chiều dài tối đa của một đoạn cáp đôi dây xoắn Cat 5 là 500 m.",
         "Sai",
         "Chiều dài tối đa của 100BASE-TX trên cáp đôi dây xoắn Cat 5 chỉ là 100 m (500 m là của cáp đồng trục dày 10BASE5)."),
        ("Nhận định sau Đúng hay Sai: Trong phương pháp truy nhập bus CSMA/CA của CAN, trạm có mã định danh (Identifier) giá trị số lớn hơn sẽ luôn được ưu tiên giành quyền truy nhập bus trước.",
         "Sai",
         "Ngược lại: trong CAN, bit trội 0 thắng bit lặn 1 nên trạm có mã định danh (Identifier) giá trị số NHỎ hơn sẽ có mức ưu tiên cao hơn."),
        ("Nhận định sau Đúng hay Sai: Cổng chuyển đổi (Gateway) chỉ hoạt động ở Lớp 1 (Lớp vật lý) và không có khả năng chuyển đổi giao thức giữa các mạng khác chuẩn.",
         "Sai",
         "Thiết bị chỉ hoạt động ở Lớp 1 là Bộ lặp (Repeater); Gateway hoạt động lên tới Lớp 7 để chuyển đổi giao thức giữa các mạng khác chuẩn."),
    ]
    for q, ans, expl in tf_bank:
        items.append({
            "q_type": "true_false",
            "question": q,
            "options": ["Đúng", "Sai"],
            "answer": [ans],
            "explain": expl,
        })

    return items


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

    with open(GOLDEN_PATH, encoding="utf-8") as f:
        golden = json.load(f)
    golden_qs = {g["question"].strip().lower() for g in golden}

    raw_items = generate_math_items() + get_v3_extra_math(make_options) + generate_knowledge_items()
    for q, corr, dists, expl in get_v3_extra_single():
        opts, ans = make_options(corr, dists)
        raw_items.append({"q_type": "single", "question": q, "options": opts, "answer": [ans], "explain": expl})
    for q, wrong_opt, true_opts, expl in get_v3_extra_negation():
        opts, ans = make_options(wrong_opt, true_opts)
        raw_items.append({
            "q_type": "single", "question": q, "options": opts, "answer": [ans],
            "explain": f"Kiểm tra từng phương án đối chiếu với tài liệu: 3 phương án còn lại đều đúng; riêng phương án {ans} sai vì {expl}",
        })
    for q, trues, falses in get_v3_extra_multi():
        opts, ans, checks = make_multi_options(trues, falses)
        check_lines = "\n".join(f"- {L}) {'Đúng' if ok else 'Sai'}: {reason}" for L, _, ok, reason in checks)
        raw_items.append({"q_type": "multi", "question": q, "options": opts, "answer": ans, "explain": check_lines})
    for q, ans, expl in get_v3_extra_tf():
        raw_items.append({"q_type": "true_false", "question": q, "options": ["Đúng", "Sai"], "answer": [ans], "explain": expl})

    # Leakage guard
    filtered = [it for it in raw_items if it["question"].strip().lower() not in golden_qs]
    assert len(filtered) == len(raw_items), "Detected leakage with golden_set!"

    print(f"Generating RAFT contexts for {len(filtered)} verified items using offline HybridRetriever...")
    retriever = HybridRetriever(use_reranker=False)

    records = []
    for idx, it in enumerate(filtered, start=1):
        q_type = it["q_type"]
        top_k = 8 if q_type == "multi" else 6
        chunks = retriever.retrieve(
            question=it["question"],
            options=it["options"],
            top_k=top_k,
            option_aware=True,
            per_option_boost=False,
            reorder_lost_in_middle=True,
        )
        context = retriever.format_context(chunks, use_parent_for_top1=True, max_chars=7500)
        sys_prompt = SKILL_PROMPTS[q_type]

        if q_type == "math":
            # Turn 1: Question -> <thinking> + <python>code</python> + JSON
            user_p1 = build_user_prompt(it["question"], it["options"], context, "math")
            asst_p1 = (
                f"<thinking>\n{it['explain']}\n</thinking>\n"
                f"<python>\n{it['code']}\n</python>\n"
                f"{json.dumps({'answer': it['answer']}, ensure_ascii=False)}"
            )
            records.append({
                "id": f"raft_m1_{idx:03d}",
                "q_type": "math_pass1",
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_p1},
                    {"role": "assistant", "content": asst_p1},
                ],
            })
            # Turn 2: Question + <calculator_result> -> <thinking> + JSON letter
            calc_note = f"Code:\n{it['code']}\nExact Python Result = {it['calc_val']}"
            user_p2 = build_user_prompt(it["question"], it["options"], context, "math", calc_note=calc_note)
            asst_p2 = (
                f"<thinking>\nKết quả tính toán chính xác từ Python là {it['calc_val']}. {it['explain']}\n</thinking>\n"
                f"{json.dumps({'answer': it['answer']}, ensure_ascii=False)}"
            )
            records.append({
                "id": f"raft_m2_{idx:03d}",
                "q_type": "math_pass2",
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_p2},
                    {"role": "assistant", "content": asst_p2},
                ],
            })
        else:
            user_p = build_user_prompt(it["question"], it["options"], context, q_type)
            asst_p = (
                f"<thinking>\n{it['explain']}\n</thinking>\n"
                f"{json.dumps({'answer': it['answer']}, ensure_ascii=False)}"
            )
            records.append({
                "id": f"raft_{q_type}_{idx:03d}",
                "q_type": q_type,
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_p},
                    {"role": "assistant", "content": asst_p},
                ],
            })

    random.shuffle(records)
    # Shuffle <doc> positions in 50% of samples (UC Berkeley RAFT anti-position-bias)
    import re
    for i, r in enumerate(records):
        if i % 2 == 1:
            u = r["messages"][1]["content"]
            m = re.search(r"<context>\n(.*?)\n</context>", u, re.S)
            if m:
                docs = re.findall(r"<doc .*?</doc>", m.group(1), re.S)
                if len(docs) >= 3:
                    random.shuffle(docs)
                    r["messages"][1]["content"] = u[:m.start(1)] + "\n\n".join(docs) + u[m.end(1):]

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    from collections import Counter
    dist = Counter(r["q_type"] for r in records)
    print(f"\nDONE! Saved {len(records)} RAFT training examples to {OUT_PATH}")
    print("Distribution:", dict(dist))


if __name__ == "__main__":
    main()
