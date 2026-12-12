"""
Automated Web UI JavaScript + Backend Payload Equivalence Test.
Executes the ACTUAL <script> inside src/api/server.py (WEB_UI_HTML) in Node.js
across 7 real competition-day copy-paste & UI interaction scenarios and verifies
exact payload equivalence with eval_end2end.py / router.py.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.api.server import WEB_UI_HTML
from src.harness.router import classify_question

NODE_HARNESS = r"""
const fs = require('fs');
const vm = require('vm');

const uiScript = fs.readFileSync(process.argv[2], 'utf8');

function makeEl(id) {
  return {
    id, value: '', textContent: '', innerHTML: '', src: '',
    style: { display: '' },
    classList: { _s: new Set(), add(c){this._s.add(c);}, remove(c){this._s.delete(c);} },
    disabled: false,
  };
}

const ids = [
  'quickPaste','q','optA','optB','optC','optD','wrapC','wrapD','lblA','lblB',
  'qtype','modeHint','imgPreview','imgZone','imgStatus','btnClearImg','imgFile',
  'outCard','ans','vmBox','meta','calc','reason','btnSolve'
];
const elements = {};
for (const id of ids) elements[id] = makeEl(id);

const sandbox = {
  document: {
    getElementById: (id) => elements[id] || (elements[id] = makeEl(id)),
    addEventListener: () => {},
  },
  window: { addEventListener: () => {} },
  alert: () => {},
  fetch: async () => ({ json: async () => ({}) }),
  FileReader: function() {},
  console,
};
vm.createContext(sandbox);
vm.runInContext(uiScript, sandbox);

const results = [];

// Case 1: BTC Slide 5 inline 2-column copy-paste (single space between a) and b))
elements.quickPaste.value =
  "Chuẩn mạng nào sau đây sử dụng cấu trúc mạng hình sao và cáp xoắn cặp?\n" +
  "a) 10BASE-T b) 10BASE2\nc) 10BASE5 d) Token Ring";
sandbox.parseQuickPaste();
results.push({
  name: "1_btc_slide5_inline",
  payload: sandbox.buildSolvePayload().payload,
  wrapC: elements.wrapC.style.display,
});

// Case 2: Click True/False mode button
sandbox.fillTF();
elements.q.value = "Nhận định: Chuẩn RS-232 sử dụng logic dương (+3V..+15V là logic 1).";
results.push({
  name: "2_fill_tf_button",
  payload: sandbox.buildSolvePayload().payload,
  wrapC: elements.wrapC.style.display,
  wrapD: elements.wrapD.style.display,
});

// Case 3: Consecutive Math question pasted WITHOUT clicking Clear!
elements.quickPaste.value =
  "Tính thời gian lan truyền tín hiệu trên cáp dài l = 400 m với vận tốc v = 2*10^8 m/s:\n" +
  "A) 2 µs\nB) 4 µs\nC) 0,5 µs\nD) 8 µs";
sandbox.parseQuickPaste();
results.push({
  name: "3_consecutive_no_clear",
  payload: sandbox.buildSolvePayload().payload,
  wrapC: elements.wrapC.style.display,
});

// Case 4: True/False formatted as A) Sai / B) Đúng (reversed order!)
elements.quickPaste.value =
  "Nhận định sau đúng hay sai: CAN sử dụng cơ chế CSMA/CD.\nA) Sai\nB) Đúng";
sandbox.parseQuickPaste();
results.push({
  name: "4_tf_reversed_ab",
  payload: sandbox.buildSolvePayload().payload,
  wrapC: elements.wrapC.style.display,
});

// Case 5: Multi-select with BTC note "(Nhiều đáp án)"
elements.quickPaste.value =
  "(Nhiều đáp án) Các đặc điểm nào sau đây đúng với PROFIBUS-DP?\n" +
  "A) Tốc độ tối đa 12 Mbit/s\nB) Dùng chuẩn truyền dẫn RS-485\nC) Cấp nguồn trực tiếp qua cáp bus\nD) Giao tiếp theo nguyên tắc Master-Slave";
sandbox.parseQuickPaste();
results.push({
  name: "5_multi_btc_note",
  payload: sandbox.buildSolvePayload().payload,
  wrapC: elements.wrapC.style.display,
});

// Case 6: Dropdown switch -> true_false -> math
sandbox.clearAll();
elements.qtype.value = 'true_false';
sandbox.onQTypeChange();
const afterTF = { a: elements.optA.value, b: elements.optB.value, wrapC: elements.wrapC.style.display };
elements.qtype.value = 'math';
sandbox.onQTypeChange();
const afterMath = { a: elements.optA.value, b: elements.optB.value, wrapC: elements.wrapC.style.display };
results.push({ name: "6_dropdown_toggle", afterTF, afterMath });

// Case 7: Manual lowercase option prefix normalization ("a) 10BASE-T" -> "A) 10BASE-T")
sandbox.clearAll();
elements.q.value = "Test normalize?";
elements.optA.value = "a) 10BASE-T";
elements.optB.value = "b. 10BASE2";
results.push({
  name: "7_manual_prefix_norm",
  payload: sandbox.buildSolvePayload().payload,
});

console.log(JSON.stringify(results));
"""


def main():
    m = re.search(r"<script>(.*)</script>", WEB_UI_HTML, re.S)
    assert m, "Missing <script> in WEB_UI_HTML"
    js_code = m.group(1)

    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f_ui:
        f_ui.write(js_code)
        ui_path = f_ui.name
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f_h:
        f_h.write(NODE_HARNESS)
        harness_path = f_h.name

    proc = subprocess.run(["node", harness_path, ui_path], capture_output=True, text=True)
    assert proc.returncode == 0, f"Node test failed:\n{proc.stderr}"
    results = {r["name"]: r for r in json.loads(proc.stdout)}

    # Assert Case 1: Inline 2-column BTC Slide 5
    c1 = results["1_btc_slide5_inline"]
    assert c1["payload"]["options"] == ["A) 10BASE-T", "B) 10BASE2", "C) 10BASE5", "D) Token Ring"], c1
    assert c1["payload"]["q_type"] is None and c1["wrapC"] == "", c1
    assert classify_question(c1["payload"]["question"], c1["payload"]["options"])[0] == "single"
    print("[PASS] Case 1: BTC Slide 5 inline 2-column Quick-Paste")

    # Assert Case 2: True/False button hides C/D and fills Đúng/Sai
    c2 = results["2_fill_tf_button"]
    assert c2["payload"]["options"] == ["Đúng", "Sai"] and c2["payload"]["q_type"] == "true_false", c2
    assert c2["wrapC"] == "none" and c2["wrapD"] == "none", c2
    print("[PASS] Case 2: True/False mode hides C/D & sends ['Đúng', 'Sai']")

    # Assert Case 3: Consecutive Math question after TF without clicking Clear!
    c3 = results["3_consecutive_no_clear"]
    assert c3["payload"]["q_type"] is None and c3["wrapC"] == "", c3
    assert c3["payload"]["options"] == ["A) 2 µs", "B) 4 µs", "C) 0,5 µs", "D) 8 µs"], c3
    assert classify_question(c3["payload"]["question"], c3["payload"]["options"])[0] == "math"
    print("[PASS] Case 3: Consecutive question resets stale qtype & restores C/D")

    # Assert Case 4: True/False reversed A) Sai / B) Đúng
    c4 = results["4_tf_reversed_ab"]
    assert c4["payload"]["q_type"] == "true_false" and c4["payload"]["options"] == ["Sai", "Đúng"], c4
    assert c4["wrapC"] == "none", c4
    print("[PASS] Case 4: Reversed A) Sai / B) Đúng detected cleanly")

    # Assert Case 5: Multi-select with BTC note
    c5 = results["5_multi_btc_note"]
    assert c5["payload"]["q_type"] == "multi" and len(c5["payload"]["options"]) == 4, c5
    print("[PASS] Case 5: Multi-select BTC note auto-selects 'multi'")

    # Assert Case 6: Dropdown toggle
    c6 = results["6_dropdown_toggle"]
    assert c6["afterTF"] == {"a": "Đúng", "b": "Sai", "wrapC": "none"}, c6
    assert c6["afterMath"] == {"a": "", "b": "", "wrapC": ""}, c6
    print("[PASS] Case 6: Dropdown toggle auto-fills/clears & hides/shows C/D")

    # Assert Case 7: Manual lowercase prefix normalization
    c7 = results["7_manual_prefix_norm"]
    assert c7["payload"]["options"] == ["A) 10BASE-T", "B) 10BASE2"], c7
    print("[PASS] Case 7: Manual prefix normalization matches Kaggle eval format")

    print("\nWeb UI End-to-End Payload Equivalence Test: 7/7 PASS!")


if __name__ == "__main__":
    main()
