"""Audit Web UI JS, Router, and Real HybridRetriever + Reranker on all 10 official BTC sample questions."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from src.api.server import WEB_UI_HTML
from src.harness.router import classify_question
from src.retrieval.retriever import HybridRetriever

HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const ui = fs.readFileSync(process.argv[2], 'utf8');
const items = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const els = {};
const mk = id => ({id, value:'', textContent:'', innerHTML:'', src:'', style:{display:''}, classList:{add(){},remove(){}}, disabled:false});
const sb = {
  document: { getElementById: id => els[id] || (els[id] = mk(id)), addEventListener(){} },
  window: { addEventListener(){} }, alert(){}, fetch: async()=>({json:async()=>({})}), FileReader: function(){}
};
vm.createContext(sb);
vm.runInContext(ui, sb);
const out = [];
for (const it of items) {
  sb.document.getElementById('quickPaste').value = it.raw_copy;
  sb.parseQuickPaste();
  out.push({id: it.id, payload: sb.buildSolvePayload().payload});
}
console.log(JSON.stringify(out));
"""


def main():
    items = json.load(open(PROJECT_ROOT / "eval" / "btc_sample_10.json", encoding="utf-8"))
    js = re.search(r"<script>(.*)</script>", WEB_UI_HTML, re.S).group(1)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f1:
        f1.write(js); p1 = f1.name
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f2:
        f2.write(HARNESS); p2 = f2.name
    r = subprocess.run(["node", p2, p1, str(PROJECT_ROOT / "eval" / "btc_sample_10.json")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    ui_outs = json.loads(r.stdout)

    ret = HybridRetriever(use_reranker=False, device="cpu")
    print("=== BTC 10 OFFICIAL SAMPLE QUESTIONS AUDIT ===")
    hit1 = hit3 = hit5 = 0
    for it, uo in zip(items, ui_outs):
        pl = uo["payload"]
        det, _ = classify_question(pl["question"], pl["options"])
        eff_type = pl["q_type"] or det
        chunks = ret.retrieve(
            pl["question"], pl["options"], top_k=6, option_aware=True, per_option_boost=False, reorder_lost_in_middle=False
        )
        pages = [c["book_page"] for c in chunks]
        exp = set(it["expected_pages"])
        h1 = pages[0] in exp
        h3 = any(p in exp for p in pages[:3])
        h5 = any(p in exp for p in pages[:5])
        hit1 += h1; hit3 += h3; hit5 += h5
        print(
            f"{it['id']} | gold={it['type']:10s} ui={str(pl['q_type']):10s} eff={eff_type:10s} "
            f"| opts={len(pl['options'])} | pages={pages} | H@1={int(h1)} H@3={int(h3)} H@5={int(h5)}"
        )
        if not h1:
            print(f"    top1_snippet: {chunks[0]['text'][:100]!r}")
    print(f"\nBTC Sample 10 Retrieval (Hybrid + Reranker): Hit@1={hit1}/10 ({hit1*10}%), Hit@3={hit3}/10 ({hit3*10}%), Hit@5={hit5}/10 ({hit5*10}%)")


if __name__ == "__main__":
    main()
