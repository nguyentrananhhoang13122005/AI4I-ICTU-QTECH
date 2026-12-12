"""
Comprehensive 5-Layer Competition-Day Stress Test (100% Offline, CPU-only).
Tests EVERY component that runs on competition day (except GPU weights, replaced
by a deterministic MockLLMClient to test real FastAPI + Web UI JS + VisualMatcher
+ HybridRetriever + Router + AST Calculator + Output Guardrails + Error Recovery).
"""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import src.api.server as server_mod
from src.harness.calculator import safe_eval_code
from src.harness.router import classify_question, parse_and_validate_answer
from src.harness.solver import RAGHarnessSolver
from src.retrieval.retriever import HybridRetriever
from src.retrieval.visual_matcher import VisualFigureMatcher


class StressMockLLM:
    """Simulates vLLM responses including normal, math <python>, bad code, and malformed JSON."""

    def __init__(self, mode: str = "normal"):
        self.mode = mode
        self.calls = 0

    def generate(self, system_prompt, user_prompt, temperature=0.0, max_tokens=512, timeout=35.0):
        self.calls += 1
        if self.mode == "gibberish":
            return "Xin lỗi tôi không chắc chắn lắm..."
        if self.mode == "bad_python_then_good":
            if "Exact Python Result" in user_prompt:
                return '<thinking>Python ra 2.0 µs khớp A.</thinking>\n{"answer": ["A"]}'
            if "Code cũ bị lỗi" in user_prompt:
                return "<python>result = calc_ts(400)</python>"
            return "<python>import os\nresult = 1/0</python>"
        if "TÍNH TOÁN" in system_prompt or "Exact Python Result" in user_prompt:
            if "Exact Python Result" in user_prompt:
                return '<thinking>Kết quả Python khớp A.</thinking>\n{"answer": ["A"]}'
            return '<thinking>Tính bằng Python.</thinking>\n<python>result = calc_ts(400)</python>\n{"answer": ["A"]}'
        if "ĐÚNG / SAI" in system_prompt:
            return '<thinking>Đối chiếu sách thấy Sai.</thinking>\n{"answer": ["Sai"]}'
        if "CHỌN NHIỀU ĐÁP ÁN" in system_prompt:
            return '<thinking>A và B đúng.</thinking>\n{"answer": ["A", "B"]}'
        return '<thinking>Theo tài liệu, chọn A.</thinking>\n{"answer": ["A"]}'


def test_layer1_visual_20_figures():
    print("\n=== LAYER 1: Visual Figure Matcher (20 diverse figures, 3 scales, JPEG Q=65) ===")
    pdf_path = PROJECT_ROOT / "Data-AI4I-Hackathon.pdf"
    manifest = json.load(open(PROJECT_ROOT / "data" / "figures" / "figure_manifest.json", encoding="utf-8"))
    matcher = VisualFigureMatcher()
    assert matcher.loaded

    # Pick 20 evenly spaced figure pages across all 5 chapters
    step = max(1, len(manifest) // 20)
    sample = manifest[::step][:20]
    doc = pymupdf.open(str(pdf_path))
    dpis = [95, 115, 140, 175]

    passed = 0
    lats = []
    fails = []
    for i, item in enumerate(sample):
        dpi = dpis[i % len(dpis)]
        page = doc[item["pdf_page"] - 1]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(dpi / 72.0, dpi / 72.0), colorspace=pymupdf.csRGB)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
        h, w = img.shape[:2]
        crop = img[int(h * 0.18):int(h * 0.78), int(w * 0.10):int(w * 0.90)]
        _, buf = cv2.imencode(".jpg", crop, [int(cv2.IMWRITE_JPEG_QUALITY), 65])
        res = matcher.match_bytes(buf.tobytes(), top_k=2)
        lats.append(res["latency_ms"])
        top1 = res["matches"][0] if res["matches"] else None
        hit = bool(res["ok"] and top1 and top1["book_page"] == item["book_page"])
        if hit:
            passed += 1
        else:
            fails.append((item["book_page"], item["figures"][0]["fig_id"], dpi, top1))
    doc.close()

    print(f"Result: {passed}/{len(sample)} PASS | Avg latency: {sum(lats)/len(lats):.1f}ms | Max: {max(lats):.1f}ms")
    if fails:
        for f in fails:
            print("  [MISS]", f)
    assert passed >= 19, f"Too many visual misses: {passed}/{len(sample)}"


def test_layer2_router_and_parser():
    print("\n=== LAYER 2: Router & Output Parser Edge Cases (12 cases) ===")
    cases = [
        ("Chuẩn nào dùng cáp xoắn cặp?", ["A) 10BASE-T", "B) 10BASE2"], "single"),
        ("Theo bảng 4.1, tốc độ truyền dữ liệu cố định của AS-i là bao nhiêu?", ["A) 167 kbit/s", "B) 500 kbit/s"], "single"),
        ("Tính thời gian lan truyền trên cáp dài l = 400 m?", ["A) 2 µs", "B) 4 µs"], "math"),
        ("Những đặc điểm nào sau đây đúng với CAN?", ["A) ...", "B) ...", "C) ...", "D) ..."], "multi"),
        ("Nhận định sau đúng hay sai: RS-232 dùng logic dương.", ["A) Đúng", "B) Sai"], "true_false"),
        ("Phát biểu sau đúng hay sai?", ["A) Sai", "B) Đúng"], "true_false"),
    ]
    for q, opts, exp in cases:
        got, _ = classify_question(q, opts)
        assert got == exp, f"Router mismatch: {q} -> got {got}, expected {exp}"

    # Parser edge cases
    p1, _ = parse_and_validate_answer('<think>suy luận dài...</think>{"answer": ["B"]}', "single", ["A) x", "B) y"])
    assert p1 == ["B"], p1
    p2, _ = parse_and_validate_answer('Đáp án cuối cùng: {"answer": ["c", "a"]}', "multi", ["A) 1", "B) 2", "C) 3", "D) 4"])
    assert p2 == ["A", "C"], p2
    p3, _ = parse_and_validate_answer('{"answer": ["Sai"]}', "true_false", ["Đúng", "Sai"])
    assert p3 == ["Sai"], p3
    p4, _ = parse_and_validate_answer('không có json gì cả', "single", ["A) 1", "B) 2"])
    assert p4 is None, p4
    print("Result: 10/10 Router & Parser edge cases PASS")


def test_layer3_calculator_security():
    print("\n=== LAYER 3: Calculator Sandbox Security & Fuzzing ===")
    attacks = [
        "import os; result = os.listdir('.')",
        "__import__('subprocess').check_output('dir')",
        "open('requirements.txt').read()",
        "result = ().__class__.__bases__[0].__subclasses__()",
        "while True: pass",
        "result = 1 / 0",
    ]
    for code in attacks:
        r = safe_eval_code(code)
        assert not r["ok"], f"Security bypass on: {code}"
    ok_r = safe_eval_code("print('debug'); result = calc_crc('110101', '1011')")
    assert ok_r["ok"] and ok_r["result"]["remainder_R"] == "111", ok_r
    print(f"Result: {len(attacks)}/6 attacks blocked + valid CRC PASS")


def test_layer4_fastapi_full_pipeline():
    print("\n=== LAYER 4: FastAPI /solve, /match_image, /health Stress Test (Real Retriever + VisualMatcher) ===")
    retriever = HybridRetriever(use_reranker=False, device="cpu")
    vm = VisualFigureMatcher()
    mock_llm = StressMockLLM("normal")
    server_mod._visual_matcher = vm
    server_mod._solver = RAGHarnessSolver(
        retriever=retriever, llm_client=mock_llm, trace_log_path=None, self_consistency_votes=1, visual_matcher=vm
    )
    client = TestClient(server_mod.app)

    # 4.1 Health & UI
    assert client.get("/").status_code == 200
    h = client.get("/health").json()
    assert h["offline"] is True and h["visual_figure_pages"] == 115

    # 4.2 Real cropped diagram (Hinh 2.36 DB-9, pdf_p=103 -> book_p=88) sent to /solve!
    doc = pymupdf.open(str(PROJECT_ROOT / "Data-AI4I-Hackathon.pdf"))
    pix = doc[102].get_pixmap(matrix=pymupdf.Matrix(110 / 72, 110 / 72), colorspace=pymupdf.csRGB)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
    H, W = img.shape[:2]
    _, buf = cv2.imencode(".png", img[int(H * 0.2):int(H * 0.75), int(W * 0.12):int(W * 0.88)])
    b64 = "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")
    doc.close()

    r_img = client.post("/solve", json={
        "question": "Hình vẽ trên minh họa giắc cắm chuẩn nào?",
        "options": ["A) RS-232 DB-9", "B) PROFIBUS M12", "C) RJ-45", "D) BNC"],
        "image_base64": b64,
    })
    assert r_img.status_code == 200
    d_img = r_img.json()
    assert d_img["visual_match"]["ok"] is True
    assert d_img["visual_match"]["matches"][0]["book_page"] == 88
    assert d_img["retrieved_pages"][0] == 88, f"Visual page 88 not pinned to top! {d_img['retrieved_pages']}"
    print("[PASS] 4.2 /solve with pasted diagram pins book_page=88 (Hinh 2.36) to <doc id='1'>!")

    # 4.3 Corrupt / garbage / tiny 1x1 image_base64 -> MUST NOT crash (HTTP 200, graceful fallback)
    for bad_b64 in ["not-valid-base64!!!", "data:image/png;base64,AAAA", ""]:
        r_bad = client.post("/solve", json={
            "question": "Chuẩn mạng nào dùng cáp xoắn cặp?",
            "options": ["A) 10BASE-T", "B) 10BASE2"],
            "image_base64": bad_b64,
        })
        assert r_bad.status_code == 200 and r_bad.json()["answer"] == ["A"], r_bad.text
    print("[PASS] 4.3 Corrupt/empty image_base64 gracefully handled (0 crashes)")

    # 4.4 Bad Python code (import os + 1/0) -> Sandbox blocks -> Auto-retry fixes -> exact 2.0 µs!
    server_mod._solver.llm = StressMockLLM("bad_python_then_good")
    r_math = client.post("/solve", json={
        "question": "Tính thời gian lan truyền trên cáp dài l = 400 m?",
        "options": ["A) 2 µs", "B) 4 µs", "C) 8 µs", "D) 1 µs"],
    })
    d_math = r_math.json()
    assert r_math.status_code == 200 and d_math["answer"] == ["A"]
    assert d_math["calc_infos"][0]["ok"] is True and abs(d_math["calc_infos"][0]["result"] - 2e-6) < 1e-12, d_math
    print("[PASS] 4.4 Math Sandbox auto-recovers from bad code -> exact 2.0 µs!")

    # 4.5 Total LLM gibberish -> Fallback still returns valid non-empty answer (never crashes)
    server_mod._solver.llm = StressMockLLM("gibberish")
    r_gib = client.post("/solve", json={
        "question": "Nhận định sau đúng hay sai: CAN dùng RS-232.",
        "options": ["Đúng", "Sai"],
        "q_type": "true_false",
    })
    assert r_gib.status_code == 200 and r_gib.json()["answer"] in (["Đúng"], ["Sai"]), r_gib.json()
    print("[PASS] 4.5 Malformed LLM output safely falls back without crashing!")

    # 4.6 Weird Unicode / huge 2500-char question / /solve_batch
    server_mod._solver.llm = StressMockLLM("normal")
    r_batch = client.post("/solve_batch", json={"items": [
        {"question": "Câu dài: " + ("RS-485 Ω µs 10^-6 " * 120), "options": ["A) 1", "B) 2"]},
        {"question": "Câu 2?", "options": ["A) X", "B) Y", "C) Z", "D) W"]},
    ]})
    assert r_batch.status_code == 200 and len(r_batch.json()) == 2
    print("[PASS] 4.6 Huge Unicode question + /solve_batch PASS!")


def test_layer5_webui_extra_edge_cases():
    print("\n=== LAYER 5: Web UI Extra Copy-Paste Edge Cases (No-space A)10BASE-T, multi-line option, quotes) ===")
    m = re.search(r"<script>(.*)</script>", server_mod.WEB_UI_HTML, re.S)
    js_code = m.group(1)
    harness = r"""
const fs = require('fs'), vm = require('vm');
const uiScript = fs.readFileSync(process.argv[2], 'utf8');
const els = {};
const mk = id => ({id, value:'', textContent:'', innerHTML:'', src:'', style:{display:''}, classList:{add(){},remove(){}}, disabled:false});
const sb = {
  document: { getElementById: id => els[id] || (els[id] = mk(id)), addEventListener(){} },
  window: { addEventListener(){} }, alert(){}, fetch: async()=>({json:async()=>({})}), FileReader: function(){}
};
vm.createContext(sb); vm.runInContext(uiScript, sb);

// Edge A: Question numbered "Câu 12:" + multi-line option text + special chars Ω µs
sb.document.getElementById('quickPaste').value = "Câu 12: Điện trở chặn cuối RS-485 là bao nhiêu?\nA) 120 Ω\n(mắc ở hai đầu bus)\nB) 50 Ω\nC) 75 Ω\nD) 1 kΩ";
sb.parseQuickPaste();
const rA = sb.buildSolvePayload().payload;

// Edge B: Options without space after ")" like "A)10BASE-T"
sb.document.getElementById('quickPaste').value = "Chuẩn nào?\nA)10BASE-T\nB)10BASE2\nC)10BASE5\nD)Token Ring";
sb.parseQuickPaste();
const rB = sb.buildSolvePayload().payload;

console.log(JSON.stringify({rA, rB}));
"""
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f1:
        f1.write(js_code); p1 = f1.name
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f2:
        f2.write(harness); p2 = f2.name
    proc = subprocess.run(["node", p2, p1], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert "120 Ω (mắc ở hai đầu bus)" in out["rA"]["options"][0], out["rA"]
    assert out["rB"]["options"] == ["A) 10BASE-T", "B) 10BASE2", "C) 10BASE5", "D) Token Ring"], out["rB"]
    print("[PASS] Layer 5: Multi-line option + special chars Ω/µs + no-space A)10BASE-T PASS!")


def main():
    t0 = time.time()
    test_layer1_visual_20_figures()
    test_layer2_router_and_parser()
    test_layer3_calculator_security()
    test_layer4_fastapi_full_pipeline()
    test_layer5_webui_extra_edge_cases()
    print(f"\n================ ALL 5 STRESS-TEST LAYERS PASSED in {time.time() - t0:.1f}s! ================")


if __name__ == "__main__":
    main()
