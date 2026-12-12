from src.harness.calculator import safe_eval_code

TESTS = [
    ("Q11 T_s 400m (us)", "calc_ts(400) * 1e6", 2.0),
    ("Q12 CSMA/CA 500k (m)", "calc_csmaca_max_len(500e3)", 200.0),
    ("Q13 CSMA/CD 100M 100m", "calc_csmacd_min_bits(100, 100e6)", 100.0),
    ("Q14 Eff 8/11 p=1e-3", "round(calc_efficiency(8, 11, 1e-3), 2)", 0.72),
    ("Q15 AS-i 1 err (ms)", "round(calc_asi_cycle_ms(31, 2, 1), 2)", 5.10),
    ("Q16 Nyquist 10k X=4", "calc_nyquist(10e3, 4) / 1e3", 40.0),
    ("Q17 CRC 110101/1011", "calc_crc('110101', '1011')['remainder_R']", "111"),
    ("Security block import", "import os", None),
]

passed = 0
for name, code, expected in TESTS:
    res = safe_eval_code(code)
    if expected is None:
        ok = not res["ok"]
    else:
        ok = res["ok"] and res["result"] == expected
    passed += int(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name:24s} -> {res}")

print(f"\nCalculator unit tests: {passed}/{len(TESTS)} passed")
assert passed == len(TESTS)
