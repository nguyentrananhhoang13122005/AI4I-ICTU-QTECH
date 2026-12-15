import ast
import math
from typing import Any

# ---- Built-in Industrial Networking Formula Helpers (Hoàng Minh Sơn, 2006) ----

def calc_ts(l_m: float, eps: float = None, k: float = 0.67) -> float:
    """Thời gian lan truyền tín hiệu T_s (giây) = l / (k * c), c = 3e8 m/s."""
    if eps is not None:
        # Dielectric constant eps is always >= 1.0; if caller passes 0 < eps < 1 (e.g. k=0.67), treat as velocity factor k
        k = eps if (0.0 < eps < 1.0) else (1.0 / math.sqrt(eps))
        return l_m / (k * 300_000_000.0)
    # Book simplification: T_s (s) = l / 200_000_000 when k ≈ 0.67
    return l_m / 200_000_000.0

def calc_csmacd_min_bits(l_m: float, v_bps: float) -> float:
    """Điều kiện CSMA/CD: lv < 100_000_000 * n => n > lv / 100_000_000."""
    return (l_m * v_bps) / 100_000_000.0

def calc_csmaca_max_len(v_bps: float) -> float:
    """Điều kiện CSMA/CA: lv < 100_000_000 => l < 100_000_000 / v."""
    return 100_000_000.0 / v_bps

def calc_mtbf(n_bits: float, v_bps: float, R: float) -> float:
    """T_MTBF (giây) = n / (v * R)."""
    return n_bits / (v_bps * R)

def calc_efficiency(m_data_bits: float = None, n_total_bits: float = None, p_ber: float = None, **kwargs) -> float:
    """Hiệu suất truyền dữ liệu E = m * (1 - p)^n / n."""
    m = m_data_bits if m_data_bits is not None else kwargs.get("m")
    n = n_total_bits if n_total_bits is not None else kwargs.get("n")
    p = p_ber if p_ber is not None else kwargs.get("p")
    return m * ((1.0 - p) ** n) / n

def calc_crc(data_bits, poly_bits) -> dict[str, str]:
    """Chia đa thức nhị phân (XOR không nhớ) theo mục 2.6.4."""
    I = str(data_bits).strip().replace(" ", "")
    G = str(poly_bits).strip().replace(" ", "")
    r = len(G) - 1
    P = list(I + "0" * r)
    g_len = len(G)
    for i in range(len(I)):
        if P[i] == "1":
            for j in range(g_len):
                P[i + j] = "0" if P[i + j] == G[j] else "1"
    R = "".join(P[-r:]) if r > 0 else ""
    return {"P": I + "0" * r, "remainder_R": R, "transmitted_D": I + R}

def calc_parity(data_bits, mode: str = "even") -> int:
    """Tính bit chẵn lẻ (parity chẵn: p=0 nếu tổng bit 1 chẵn; parity lẻ: p=0 nếu lẻ)."""
    ones = str(data_bits).count("1")
    if str(mode).lower() in ("even", "chan", "chẵn"):
        return 0 if ones % 2 == 0 else 1
    return 0 if ones % 2 == 1 else 1

def calc_bit_stuffing(bits, n_ones: int = 5) -> str:
    """Nhồi 1 bit 0 sau mỗi n_ones bit 1 liên tiếp (HDLC)."""
    out = []
    cnt = 0
    for b in str(bits).strip():
        out.append(b)
        if b == "1":
            cnt += 1
            if cnt == n_ones:
                out.append("0")
                cnt = 0
        else:
            cnt = 0
    return "".join(out)

def calc_nyquist(H_hz: float = None, X_levels: float = None, **kwargs) -> float:
    """Định lý Nyquist (bit/s): 2 * H * log2(X)."""
    h = H_hz if H_hz is not None else kwargs.get("H", kwargs.get("h"))
    x = X_levels if X_levels is not None else kwargs.get("X", kwargs.get("x"))
    return 2.0 * h * math.log2(x)

def calc_shannon(H_hz: float = None, snr_linear: float = None, **kwargs) -> float:
    """Định lý Shannon (bit/s): H * log2(1 + S/N)."""
    h = H_hz if H_hz is not None else kwargs.get("H", kwargs.get("h"))
    snr = snr_linear if snr_linear is not None else kwargs.get("snr", kwargs.get("SNR", kwargs.get("S_N")))
    return h * math.log2(1.0 + snr)

def calc_asi_cycle_ms(num_slaves: int = None, extra_frames: int = None, errors: int = None, bits_per_tx: int = 25, bit_us: float = 6.0, **kwargs) -> float:
    """Chu kỳ bus AS-i (ms): (num_slaves + extra_frames + errors) * bits_per_tx * bit_us / 1000."""
    sl = num_slaves if num_slaves is not None else kwargs.get("slaves", 31)
    # If called with 2 positional args calc_asi_cycle_ms(slaves, errors), treat 2nd arg as errors with default extra=2!
    if extra_frames is not None and errors is None and "extra" not in kwargs and "err" not in kwargs:
        ex, er = 2, extra_frames
    else:
        ex = extra_frames if extra_frames is not None else kwargs.get("extra", 2)
        er = errors if errors is not None else kwargs.get("err", 0)
    # Per Hoàng Minh Sơn (p.210-211), AS-i bus cycle ALWAYS includes 2 default management frames
    if ex == 0:
        ex = 2
    return (sl + ex + er) * bits_per_tx * bit_us / 1000.0

def calc_beb_prob(collision_num: int) -> float:
    """Xác suất 2 trạm xung đột tới lần thứ i theo thuật toán BEB Ethernet (tr.231)."""
    if collision_num <= 1:
        return 1.0
    p = 0.5  # i = 2
    for i in range(3, collision_num + 1):
        p = p / (2 ** (i - 1))
    return p

def calc_ethernet_opt_eff(e: float, v: float, l: float, c: float, n: float) -> float:
    """Hiệu suất tối ưu Ethernet: 1 / (1 + 2*e*v*l / (c*n))."""
    return 1.0 / (1.0 + (2.0 * e * v * l) / (c * n))

# ---- Safe Restricted Python Evaluator (100% Offline, No OS/IO/Network) ----

SAFE_BUILTINS = {
    "abs": abs, "round": round, "min": min, "max": max, "sum": sum,
    "len": len, "int": int, "float": float, "str": str, "pow": pow,
    "bin": bin, "hex": hex, "range": range, "list": list, "tuple": tuple,
}

SAFE_GLOBALS = {
    "__builtins__": SAFE_BUILTINS,
    "math": math,
    "log2": math.log2,
    "log10": math.log10,
    "sqrt": math.sqrt,
    "atan": math.atan,
    "asin": math.asin,
    "degrees": math.degrees,
    "radians": math.radians,
    "calc_ts": calc_ts,
    "calc_csmacd_min_bits": calc_csmacd_min_bits,
    "calc_csmaca_max_len": calc_csmaca_max_len,
    "calc_mtbf": calc_mtbf,
    "calc_efficiency": calc_efficiency,
    "calc_crc": calc_crc,
    "calc_parity": calc_parity,
    "calc_bit_stuffing": calc_bit_stuffing,
    "calc_nyquist": calc_nyquist,
    "calc_shannon": calc_shannon,
    "calc_asi_cycle_ms": calc_asi_cycle_ms,
    "calc_beb_prob": calc_beb_prob,
    "calc_ethernet_opt_eff": calc_ethernet_opt_eff,
}

FORBIDDEN_NODES = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.With, ast.Try, ast.ClassDef, ast.While)

def _safe_range(*args):
    r = range(*args)
    if len(r) > 100_000:
        raise ValueError("Range too large (>100,000) in sandbox")
    return r

def safe_eval_code(code: str) -> dict[str, Any]:
    """Execute short math/formula Python snippet safely and return `result` or last expression."""
    code = code.strip()
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as e:
        return {"ok": False, "error": f"SyntaxError: {e}"}

    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN_NODES):
            return {"ok": False, "error": f"Forbidden syntax: {type(node).__name__}"}
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return {"ok": False, "error": "Forbidden dunder attribute access"}

    local_env: dict[str, Any] = {}
    printed: list[str] = []

    def _safe_print(*args, **kwargs):
        printed.append(" ".join(str(a) for a in args))

    run_builtins = dict(SAFE_BUILTINS)
    run_builtins["print"] = _safe_print
    run_builtins["range"] = _safe_range
    run_globals = dict(SAFE_GLOBALS)
    run_globals["__builtins__"] = run_builtins

    try:
        # If the last statement is an expression, capture its value automatically
        if tree.body and isinstance(tree.body[-1], ast.Expr):
            last_expr = ast.Expression(body=tree.body.pop().value)
            exec(compile(tree, "<calc>", "exec"), run_globals, local_env)
            val = eval(compile(last_expr, "<calc>", "eval"), run_globals, local_env)
            if val is not None:
                local_env.setdefault("result", val)
        else:
            exec(compile(tree, "<calc>", "exec"), run_globals, local_env)

        res = local_env.get("result")
        if res is None and printed:
            res = printed[-1]
        if res is None:
            res = local_env
        return {"ok": True, "result": res}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
