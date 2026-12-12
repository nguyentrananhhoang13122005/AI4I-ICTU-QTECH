import os
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.harness.solver import LocalOpenAIClient, LocalTransformersClient, RAGHarnessSolver
from src.retrieval.retriever import HybridRetriever
from src.retrieval.screen_ocr import ScreenQuestionOCR
from src.retrieval.visual_matcher import VisualFigureMatcher

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

app = FastAPI(title="ICTU.QTech — AI4Industry 2026 Offline RAG Harness (Port 9014)")

_solver: Optional[RAGHarnessSolver] = None
_visual_matcher: Optional[VisualFigureMatcher] = None
_screen_ocr: Optional[ScreenQuestionOCR] = None


def get_visual_matcher() -> VisualFigureMatcher:
    global _visual_matcher
    if _visual_matcher is None:
        _visual_matcher = VisualFigureMatcher()
    return _visual_matcher


def get_screen_ocr() -> ScreenQuestionOCR:
    global _screen_ocr
    if _screen_ocr is None:
        _screen_ocr = ScreenQuestionOCR()
    return _screen_ocr


def get_solver() -> RAGHarnessSolver:
    global _solver
    if _solver is None:
        use_reranker = os.getenv("USE_RERANKER", "1") == "1"
        votes = int(os.getenv("SELF_CONSISTENCY_VOTES", "1"))
        device = os.getenv("RETRIEVER_DEVICE", None)
        backend = os.getenv("LLM_BACKEND", "openai").lower()
        retriever = HybridRetriever(use_reranker=use_reranker, device=device)
        if backend == "transformers":
            llm = LocalTransformersClient(
                model=os.getenv("LOCAL_LLM_MODEL", "Qwen/Qwen3-4B-Instruct-2507"),
                load_in_4bit=os.getenv("LOAD_IN_4BIT", "1") == "1",
                lora_path=os.getenv("LOCAL_LORA_PATH", "/app/models_cache/qwen3_4b_2507_raft_lora"),
            )
        else:
            llm = LocalOpenAIClient()
        _solver = RAGHarnessSolver(
            retriever=retriever,
            llm_client=llm,
            trace_log_path=os.getenv("TRACE_LOG_PATH", "logs/trace.jsonl"),
            self_consistency_votes=votes,
            visual_matcher=get_visual_matcher(),
        )
    return _solver


class MCQRequest(BaseModel):
    question: str
    options: list[str]
    q_type: Optional[str] = None
    time_budget_s: float = 70.0
    image_base64: Optional[str] = None


class ImageMatchRequest(BaseModel):
    image_base64: str
    top_k: int = 2


class BatchMCQRequest(BaseModel):
    items: list[MCQRequest]


WEB_UI_HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ICTU.QTech — AI4Industry 2026 Offline RAG</title>
<style>
  :root { --bg:#0f172a; --card:#1e293b; --accent:#38bdf8; --ok:#22c55e; --text:#f1f5f9; --muted:#94a3b8; }
  body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--text); }
  .wrap { max-width:860px; margin:28px auto; padding:0 16px; }
  .hdr { display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; }
  .badge { background:#064e3b; color:#6ee7b7; padding:4px 10px; border-radius:999px; font-size:12px; font-weight:600; }
  .card { background:var(--card); border:1px solid #334155; border-radius:12px; padding:20px; margin-bottom:16px; }
  label { display:block; font-size:13px; color:var(--muted); margin:10px 0 4px; font-weight:600; }
  textarea, input, select { width:100%; box-sizing:border-box; background:#0f172a; color:var(--text); border:1px solid #334155; border-radius:8px; padding:10px 12px; font-size:15px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
  .row { display:flex; gap:10px; align-items:center; margin-top:14px; flex-wrap:wrap; }
  button { background:var(--accent); color:#0f172a; border:none; border-radius:8px; padding:11px 20px; font-size:15px; font-weight:700; cursor:pointer; }
  button.sec { background:#334155; color:var(--text); font-weight:600; }
  button:disabled { opacity:0.5; cursor:wait; }
  .ans-box { font-size:28px; font-weight:800; color:var(--ok); margin:6px 0 12px; }
  .meta { font-size:13px; color:var(--muted); line-height:1.6; }
  .img-zone { border:1px dashed #475569; border-radius:8px; padding:10px 12px; margin:10px 0; background:#0f172a; display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
  .img-zone.has-img { border-color:var(--accent); background:#0c1e35; }
  .img-thumb { max-height:76px; max-width:180px; border-radius:6px; border:1px solid #334155; }
  .vm-badge { background:#0c4a6e; color:#7dd3fc; padding:8px 12px; border-radius:8px; font-size:13px; margin:8px 0; border:1px solid #0369a1; }
  pre { background:#0f172a; padding:10px; border-radius:8px; overflow:auto; font-size:13px; color:#cbd5e1; }
</style>
</head>
<body>
<div class="wrap">
  <div class="hdr">
    <div>
      <h2 style="margin:0;">ICTU.QTech — Trợ lý Kỹ thuật AI4Industry 2026</h2>
      <div style="color:#94a3b8;font-size:13px;">Hybrid RAG (1.185 chunks) + Python Calculator Sandbox + Qwen3-4B-Instruct-2507 RAFT (Tổng 5.16B ≤ 7B)</div>
    </div>
    <span class="badge">100% OFFLINE • PORT 9014</span>
  </div>

  <div class="card">
    <label for="quickPaste">⚡ Dán nhanh nguyên khối (Quick-Paste: Câu hỏi + A/B/C/D cùng lúc → tự tách & bấm Ctrl+Enter để giải ngay):</label>
    <textarea id="quickPaste" rows="4" placeholder="Dán nguyên câu hỏi kèm A) ... B) ... C) ... D) ... vào đây, hệ thống tự động tách!"></textarea>
    <div class="row" style="margin-top:8px;margin-bottom:10px;">
      <button class="sec" onclick="parseQuickPaste()">Tách vào các ô bên dưới</button>
      <button onclick="parseQuickPaste(); solve();">⚡ Tách & Giải ngay (Ctrl+Enter)</button>
    </div>

    <div id="imgZone" class="img-zone">
      <div style="display:flex;align-items:center;gap:10px;flex:1;">
        <img id="imgPreview" class="img-thumb" style="display:none;" />
        <div>
          <div style="font-size:13px;font-weight:600;color:#e2e8f0;">📷 Chụp ảnh câu hỏi trên Meet (<kbd>Win+Shift+S</kbd>) → bấm <kbd>Ctrl+V</kbd> ngay tại đây!</div>
          <div id="imgStatus" style="font-size:12px;color:#94a3b8;">Chế độ mặc định: OCR Tiếng Việt 100% Offline (~0.4s, 0.002B) → tự điền câu hỏi & A/B/C/D để bạn kiểm tra nhanh!</div>
        </div>
      </div>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <select id="pasteMode" style="width:auto;padding:7px 10px;font-size:13px;">
          <option value="ocr">📝 OCR đọc chữ câu hỏi Meet</option>
          <option value="figure">🔍 Khớp hình vẽ trong sách</option>
        </select>
        <input type="file" id="imgFile" accept="image/*" style="display:none;" onchange="handleFileSelect(event)" />
        <button type="button" class="sec" style="padding:7px 12px;font-size:13px;" onclick="document.getElementById('imgFile').click()">Chọn file ảnh</button>
        <button type="button" id="btnClearImg" class="sec" style="padding:7px 12px;font-size:13px;display:none;" onclick="clearImage()">Xóa ảnh</button>
      </div>
    </div>

    <label for="q">Câu hỏi trắc nghiệm:</label>
    <textarea id="q" rows="2" placeholder="VD: Chuẩn mạng nào sau đây sử dụng cấu trúc mạng hình sao và cáp xoắn cặp?"></textarea>

    <div id="modeHint" style="font-size:12px;color:#38bdf8;margin:6px 0 2px;min-height:16px;"></div>
    <div class="grid">
      <div><label id="lblA">Phương án A</label><input id="optA" placeholder="A) ..." /></div>
      <div><label id="lblB">Phương án B</label><input id="optB" placeholder="B) ..." /></div>
      <div id="wrapC"><label>Phương án C</label><input id="optC" placeholder="C) ..." /></div>
      <div id="wrapD"><label>Phương án D</label><input id="optD" placeholder="D) ..." /></div>
    </div>

    <div class="row">
      <select id="qtype" style="width:auto;" onchange="onQTypeChange()">
        <option value="">Tự động nhận diện dạng câu</option>
        <option value="single">Một đáp án (Single)</option>
        <option value="math">Tính toán (Math + Python)</option>
        <option value="multi">Nhiều đáp án (Multi-select)</option>
        <option value="true_false">Đúng / Sai (True/False)</option>
      </select>
      <button id="btnSolve" onclick="solve()">Giải ngay</button>
      <button class="sec" onclick="fillTF()">Chế độ Đúng/Sai</button>
      <button class="sec" onclick="clearAll()">Xóa trắng</button>
    </div>
  </div>

  <div id="outCard" class="card" style="display:none;">
    <div style="font-size:13px;color:#94a3b8;">ĐÁP ÁN CHỐT:</div>
    <div id="ans" class="ans-box"></div>
    <div id="vmBox" class="vm-badge" style="display:none;"></div>
    <div id="meta" class="meta"></div>
    <pre id="calc" style="display:none;"></pre>
    <pre id="reason" style="display:none;white-space:pre-wrap;margin-top:10px;"></pre>
    <details id="ctxWrap" style="display:none;margin-top:10px;">
      <summary style="cursor:pointer;color:#38bdf8;font-size:13px;font-weight:600;">📖 Xem trích đoạn giáo trình gốc đã truy xuất (để đối chiếu)</summary>
      <pre id="ctxBox" style="white-space:pre-wrap;margin-top:8px;max-height:360px;"></pre>
    </details>
  </div>
</div>
<script>
let pastedImageBase64 = null;

async function setImageDataUrl(dataUrl, label){
  const mode = (document.getElementById('pasteMode') || {}).value || 'ocr';
  const prev = document.getElementById('imgPreview');
  prev.src = dataUrl;
  prev.style.display = 'block';
  document.getElementById('imgZone').classList.add('has-img');
  document.getElementById('btnClearImg').style.display = 'inline-block';

  if(mode === 'ocr'){
    pastedImageBase64 = null; // Text screenshot only; do NOT attach as textbook figure
    document.getElementById('imgStatus').textContent = 'Đang OCR đọc chữ tiếng Việt từ ảnh (' + label + ')...';
    try {
      const r = await fetch('/ocr_question', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({image_base64: dataUrl})
      });
      const res = await r.json();
      if(res.ok && res.text){
        document.getElementById('quickPaste').value = res.text;
        parseQuickPaste();
        document.getElementById('imgStatus').innerHTML =
          '<span style="color:#6ee7b7;font-weight:600;">✓ Đã OCR xong trong ' + res.latency_ms +
          'ms! Hãy liếc kiểm tra nhanh các ô bên dưới rồi bấm Ctrl+Enter để giải.</span>';
      } else {
        document.getElementById('imgStatus').textContent = '⚠️ OCR chưa đọc được chữ: ' + (res.error || 'ảnh mờ/trống');
      }
    } catch(e){
      document.getElementById('imgStatus').textContent = '⚠️ Lỗi gọi /ocr_question: ' + e;
    }
    return;
  }

  pastedImageBase64 = dataUrl;
  document.getElementById('imgStatus').textContent = 'Đã gắn ảnh: ' + label + ' — đang nhận diện hình trong sách...';
  try {
    const r = await fetch('/match_image', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({image_base64: dataUrl, top_k: 2})
    });
    const vm = await r.json();
    if(vm.ok && vm.matches && vm.matches.length){
      const m = vm.matches[0];
      document.getElementById('imgStatus').innerHTML =
        '<span style="color:#6ee7b7;font-weight:600;">✓ Khớp (' + vm.latency_ms + 'ms): ' +
        (m.figures || []).join(' ; ') + ' — Trang sách ' + m.book_page +
        ' (inliers=' + m.inliers + ', ' + m.confidence + ')</span>';
    } else {
      document.getElementById('imgStatus').textContent =
        'Đã gắn ảnh: ' + label + ' (chưa khớp rõ hình vẽ trong sách — sẽ dùng truy xuất văn bản)';
    }
  } catch(e){
    document.getElementById('imgStatus').textContent = 'Đã gắn ảnh: ' + label;
  }
}
function clearImage(){
  pastedImageBase64 = null;
  document.getElementById('imgPreview').style.display = 'none';
  document.getElementById('imgPreview').src = '';
  document.getElementById('imgFile').value = '';
  document.getElementById('imgZone').classList.remove('has-img');
  document.getElementById('imgStatus').textContent = '100% Offline OpenCV SIFT (0 VRAM, ~0.4s) → tự nhận diện Hình X.Y & Trang sách!';
  document.getElementById('btnClearImg').style.display = 'none';
}
function handleFileSelect(ev){
  const f = ev.target.files && ev.target.files[0];
  if(!f) return;
  const r = new FileReader();
  r.onload = () => setImageDataUrl(r.result, f.name);
  r.readAsDataURL(f);
}
window.addEventListener('paste', ev => {
  const items = (ev.clipboardData || ev.originalEvent.clipboardData || {}).items || [];
  for(const it of items){
    if(it.type && it.type.startsWith('image/')){
      const blob = it.getAsFile();
      if(blob){
        const r = new FileReader();
        r.onload = () => setImageDataUrl(r.result, 'Clipboard (' + Math.round(blob.size/1024) + ' KB)');
        r.readAsDataURL(blob);
      }
      break;
    }
  }
});

function syncOptionLayout(){
  const val = document.getElementById('qtype').value;
  const isTF = (val === 'true_false');
  document.getElementById('wrapC').style.display = isTF ? 'none' : '';
  document.getElementById('wrapD').style.display = isTF ? 'none' : '';
  document.getElementById('lblA').textContent = isTF ? 'Lựa chọn 1 (A)' : 'Phương án A';
  document.getElementById('lblB').textContent = isTF ? 'Lựa chọn 2 (B)' : 'Phương án B';
  const hints = {
    '': '',
    'single': 'Chế độ Một đáp án: hệ thống chọn duy nhất 1 phương án đúng (A/B/C/D).',
    'math': '🧮 Chế độ Tính toán: hệ thống ép chạy máy tính Python Sandbox trước khi chốt đáp án.',
    'multi': '☑️ Chế độ Nhiều đáp án: hệ thống kiểm tra độc lập từng ý A/B/C/D và trả về tất cả ý đúng.',
    'true_false': '✓/✗ Chế độ Đúng / Sai: đã ẩn C/D và điền sẵn A=Đúng, B=Sai (có thể sửa tay nếu đề đảo).'
  };
  document.getElementById('modeHint').textContent = hints[val] || '';
}

function parseQuickPaste(){
  const raw = document.getElementById('quickPaste').value.trim();
  if(!raw) return;
  // Normalize inline options like "a) 10BASE-T b) 10BASE2" or "A. Đúng B. Sai" onto separate lines
  let normalized = raw.replace(/(\s{2,}|\t+)(?=[A-Da-d]\s*[\)\.\:\-]\s+)/g, '\n');
  normalized = normalized.replace(/(\s+)(?=[A-Da-d]\)\s+)/g, '\n');
  normalized = normalized.replace(/(\s+)(?=[Bb]\.\s*(?:Đúng|Sai|True|False))/g, '\n');
  const lines = normalized.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
  let qLines = [], opts = {A:'', B:'', C:'', D:''}, cur = null;
  for(const ln of lines){
    const m = ln.match(/^([A-Da-d])\s*[\)\.\:\-]\s*(.+)$/);
    if(m){ cur = m[1].toUpperCase(); opts[cur] = m[2].trim(); }
    else if(cur){ opts[cur] += ' ' + ln; }
    else { qLines.push(ln); }
  }
  if(qLines.length) document.getElementById('q').value = qLines.join(' ');
  // Reset qtype & old options so stale state from previous question NEVER leaks!
  document.getElementById('qtype').value = '';
  ['A','B','C','D'].forEach(L=>{ document.getElementById('opt'+L).value = opts[L] || ''; });
  const hasTFText = /(?:đúng\s*(?:hay|\/)\s*sai|true\s*\/\s*false)/i.test(raw);
  const hasTFOpts = !opts.C && !opts.D && /^(Đúng|Sai|True|False)$/i.test(opts.A) && /^(Đúng|Sai|True|False)$/i.test(opts.B);
  if((hasTFText && !opts.C && !opts.D) || hasTFOpts){
    if(!opts.A && !opts.B){ fillTF(); return; }
    document.getElementById('qtype').value = 'true_false';
  } else if(/(?:nhiều đáp án|chọn các|chọn tất cả|multi[\-\s]?select)/i.test(raw)){
    document.getElementById('qtype').value = 'multi';
  }
  syncOptionLayout();
}
document.addEventListener('keydown', e=>{
  if(e.ctrlKey && e.key==='Enter'){
    if(document.getElementById('quickPaste').value.trim()) parseQuickPaste();
    solve();
  }
});
function onQTypeChange(){
  const val = document.getElementById('qtype').value;
  const a = document.getElementById('optA').value.trim();
  const b = document.getElementById('optB').value.trim();
  if(val === 'true_false'){
    if(!a && !b){
      document.getElementById('optA').value = 'Đúng';
      document.getElementById('optB').value = 'Sai';
      document.getElementById('optC').value = '';
      document.getElementById('optD').value = '';
    }
  } else if(a === 'Đúng' && b === 'Sai'){
    document.getElementById('optA').value = '';
    document.getElementById('optB').value = '';
  }
  syncOptionLayout();
}
function fillTF(){
  document.getElementById('optA').value='Đúng';
  document.getElementById('optB').value='Sai';
  document.getElementById('optC').value='';
  document.getElementById('optD').value='';
  document.getElementById('qtype').value='true_false';
  syncOptionLayout();
}
function clearAll(){
  ['quickPaste','q','optA','optB','optC','optD'].forEach(id=>document.getElementById(id).value='');
  document.getElementById('qtype').value='';
  clearImage();
  syncOptionLayout();
  document.getElementById('outCard').style.display='none';
}
function buildSolvePayload(){
  const q = document.getElementById('q').value.trim();
  const qtype = document.getElementById('qtype').value || null;
  const slots = qtype === 'true_false' ? ['A','B'] : ['A','B','C','D'];
  const rawOpts = slots.map(L => [L, document.getElementById('opt'+L).value.trim()]).filter(x=>x[1]);
  const options = rawOpts.map(([L, txt]) => {
    if(qtype==='true_false' || /^(Đúng|Sai|True|False)$/i.test(txt)) return txt;
    const stripped = txt.replace(/^[A-Da-d]\s*[\)\.\:\-]\s*/, '');
    return L + ') ' + stripped;
  });
  const payload = {question: q, options: options, q_type: qtype};
  if(pastedImageBase64) payload.image_base64 = pastedImageBase64;
  return {payload, rawOpts};
}
async function solve(){
  const {payload, rawOpts} = buildSolvePayload();
  if(!payload.question){ alert('Vui lòng nhập câu hỏi!'); return; }
  const btn = document.getElementById('btnSolve');
  btn.disabled = true; btn.textContent = 'Đang suy luận...';
  try {
    const res = await fetch('/solve', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    document.getElementById('outCard').style.display='block';
    let ansText = (data.answer || []).join(', ');
    if(data.q_type === 'true_false' && data.answer && data.answer.length === 1){
      const val = data.answer[0].toLowerCase();
      const matchedOpt = rawOpts.find(([L, txt]) => txt.toLowerCase().includes(val));
      if(matchedOpt) ansText += '  (→ chọn ' + matchedOpt[0] + ')';
    }
    document.getElementById('ans').textContent = ansText;
    const vmEl = document.getElementById('vmBox');
    if(data.visual_match && data.visual_match.ok && data.visual_match.matches && data.visual_match.matches.length){
      const m = data.visual_match.matches[0];
      vmEl.style.display = 'block';
      vmEl.textContent = '📷 Nhận diện ảnh (' + data.visual_match.latency_ms + 'ms): ' +
        (m.figures || []).join(' ; ') + ' — Trang sách ' + m.book_page +
        ' (inliers=' + m.inliers + ', ' + m.confidence + ')';
    } else if(data.visual_match){
      vmEl.style.display = 'block';
      vmEl.textContent = '📷 Ảnh đã dán không khớp rõ với hình vẽ nào trong sách (dùng truy xuất văn bản thuần).';
    } else {
      vmEl.style.display = 'none';
    }
    document.getElementById('meta').innerHTML =
      '<b>Dạng câu:</b> ' + data.q_type +
      ' &nbsp;|&nbsp; <b>Thời gian:</b> ' + (data.latency_ms/1000).toFixed(2) + 's' +
      ' &nbsp;|&nbsp; <b>Trang sách truy xuất:</b> ' + JSON.stringify(data.retrieved_pages);
    const calcEl = document.getElementById('calc');
    if(data.calc_infos && data.calc_infos.length){
      calcEl.style.display='block';
      calcEl.textContent = 'Python Calculator Sandbox: ' + JSON.stringify(data.calc_infos, null, 2);
    } else {
      calcEl.style.display='none';
    }
    const rEl = document.getElementById('reason');
    if(data.reasoning){
      rEl.style.display='block';
      rEl.textContent = 'Suy luận & Kiểm chứng:\n' + data.reasoning;
    } else {
      rEl.style.display='none';
    }
    const ctxW = document.getElementById('ctxWrap');
    if(data.context_excerpt){
      ctxW.style.display='block';
      ctxW.open = false;
      document.getElementById('ctxBox').textContent = data.context_excerpt;
    } else {
      ctxW.style.display='none';
    }
  } catch(e){
    alert('Lỗi gọi /solve: ' + e);
  } finally {
    btn.disabled = false; btn.textContent = 'Giải ngay';
  }
}
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def web_ui():
    return WEB_UI_HTML


@app.get("/health")
def health():
    vm = get_visual_matcher()
    ocr = get_screen_ocr()
    return {
        "status": "ok",
        "team": "ICTU.QTech",
        "port": 9014,
        "offline": True,
        "visual_matcher_loaded": vm.loaded,
        "visual_figure_pages": len(vm.entries),
        "screen_ocr_available": ocr.available,
    }


@app.post("/ocr_question")
def ocr_question(req: ImageMatchRequest):
    return get_screen_ocr().ocr_base64(req.image_base64)


@app.post("/match_image")
def match_image(req: ImageMatchRequest):
    return get_visual_matcher().match_base64(req.image_base64, top_k=req.top_k)


@app.post("/solve")
def solve_one(req: MCQRequest):
    solver = get_solver()
    return solver.solve(
        question=req.question,
        options=req.options,
        q_type=req.q_type,
        time_budget_s=req.time_budget_s,
        image_base64=req.image_base64,
    )


@app.post("/solve_batch")
def solve_batch(req: BatchMCQRequest):
    solver = get_solver()
    return [
        solver.solve(
            question=it.question,
            options=it.options,
            q_type=it.q_type,
            time_budget_s=it.time_budget_s,
            image_base64=it.image_base64,
        )
        for it in req.items
    ]
