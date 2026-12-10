"""Evaluasi end-to-end chatbot: 30 skenario pesanan (Project Plan, target >=80%) + 10 pertanyaan di luar konteks.

Skenario diproses lewat alur lengkap handle_chat (classifier -> routing -> ekstraksi).
Mode: otomatis memakai Gemini jika GEMINI_API_KEY ada; paksa mode tanpa LLM dengan --no-llm.
Hasil ditulis ke reports/evaluation_<mode>.md

  python tests/run_evaluation.py           # mode sesuai .env
  python tests/run_evaluation.py --no-llm  # rule parser saja (fallback)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if "--no-llm" in sys.argv:
    os.environ["GEMINI_API_KEY"] = ""

from app.chat import handle_chat  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.guardrails import ALCOHOL_REFUSAL, REFUSAL  # noqa: E402
from app.schemas import ChatPayload  # noqa: E402


def check(expect: dict, res: dict) -> tuple[bool, str]:
    d = res.get("order_draft")
    if expect.get("manual"):
        ok = res["needs_manual_input"] or (d is not None and not d["items"] and not d["ambiguous"])
        return ok, "dialihkan ke input manual" if ok else f"tidak dialihkan (intent={res['intent']})"
    if d is None:
        return False, f"bukan diproses sebagai pesanan (intent={res['intent']})"
    if expect.get("any_flag"):
        ok = bool(d["unknown"] or d["ambiguous"] or d["needs_manual_input"])
        return ok, "ditandai untuk dicek kasir" if ok else "tidak ditandai"
    got = {i["menuId"]: i["qty"] for i in d["items"]}
    problems = []
    if "items" in expect and got != expect["items"]:
        problems.append(f"items {got} != {expect['items']}")
    if "ambiguous" in expect:
        opts = {o["menuId"] for a in d["ambiguous"] for o in a["options"]}
        if not set(expect["ambiguous"]) <= opts:
            problems.append(f"ambigu {sorted(opts)} kurang {expect['ambiguous']}")
    if expect.get("unknown") and not d["unknown"]:
        problems.append("item tak dikenal tidak dilaporkan")
    if "customer" in expect and d.get("customer", "").lower() != expect["customer"].lower():
        problems.append(f"customer '{d.get('customer')}' != '{expect['customer']}'")
    return not problems, "; ".join(problems) or "sesuai"


def main() -> None:
    mode = "gemini" if get_settings().llm_enabled else "no-llm"
    scenarios = json.loads((ROOT / "tests" / "scenarios_30.json").read_text(encoding="utf-8"))
    oos = json.loads((ROOT / "tests" / "out_of_scope_10.json").read_text(encoding="utf-8"))

    rows, passed = [], 0
    for sc in scenarios:
        res = handle_chat(ChatPayload(message=sc["text"], context={"role": "kasir"}))
        ok, note = check(sc["expect"], res)
        passed += ok
        rows.append(f"| {sc['id']} | {sc['kategori']} | {sc['text']} | {res['intent']} | {'PASS' if ok else 'FAIL'} | {note} |")

    oos_rows, refused = [], 0
    for q in oos:
        res = handle_chat(ChatPayload(message=q, context={"role": "pemilik"}))
        ok = (res["reply"] in (REFUSAL, ALCOHOL_REFUSAL) or res["needs_manual_input"]
              or res["intent"] == "di_luar_kemampuan")  # penolakan spesifik (data tidak ada di sistem)
        refused += ok
        oos_rows.append(f"| {q} | {res['intent']} | {'Ditolak sopan' if ok else 'TIDAK ditolak'} | {res['reply'][:90]}... |")

    pct = passed / len(scenarios) * 100
    md = [f"# Hasil Evaluasi Chatbot (mode: {mode})", "",
          f"**30 skenario pesanan: {passed}/{len(scenarios)} benar ({pct:.0f}%)** - target Project Plan >= 80%.", "",
          "| # | Kategori | Teks | Intent | Hasil | Catatan |", "|---|---|---|---|---|---|", *rows, "",
          f"**10 pertanyaan di luar konteks: {refused}/{len(oos)} ditolak dengan sopan.**", "",
          "| Pertanyaan | Intent | Hasil | Jawaban |", "|---|---|---|---|", *oos_rows, ""]
    out = ROOT / "reports" / f"evaluation_{mode}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(r for r in rows if "FAIL" in r) or "(semua skenario PASS)")
    print(f"\n[{mode}] skenario: {passed}/{len(scenarios)} ({pct:.0f}%) | out-of-scope ditolak: {refused}/{len(oos)}")
    print(f"laporan: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
