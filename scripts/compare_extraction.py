"""Bandingkan ekstraksi pesanan: Gemini (JSON terstruktur) vs rule parser, pada 30 skenario yang sama.

Hanya mengukur komponen ekstraksi (bukan routing intent), supaya perbandingannya adil:
input teks yang sama -> draft -> dicek dengan fungsi `check()` yang sama dengan tests/run_evaluation.py.

Jalankan:  python scripts/compare_extraction.py [--sleep 4.5]
Output:    reports/extraction_comparison.md + .json
Catatan: kuota Gemini tier gratis dibatasi per menit, jadi panggilan diberi jeda.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from app.catalog import default_menus  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.extraction.order import _finish, _validate_llm_output  # noqa: E402
from app.extraction.rule_parser import parse_order  # noqa: E402
from app.llm import gemini, prompts  # noqa: E402
from run_evaluation import check  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sleep", type=float, default=4.5, help="jeda antar panggilan Gemini (detik)")
    ap.add_argument("--file", default="tests/scenarios_30.json", help="file skenario")
    ap.add_argument("--name", default="extraction_comparison", help="nama file laporan di reports/")
    args = ap.parse_args()
    if not get_settings().llm_enabled:
        sys.exit("GEMINI_API_KEY belum diisi.")

    menus = [m for m in default_menus() if m.get("aktif", True)]
    scenarios = json.loads((ROOT / args.file).read_text(encoding="utf-8"))
    rows, lat = [], []
    for sc in scenarios:
        rule = _finish(parse_order(sc["text"], menus))
        r_ok, r_why = check(sc["expect"], {"intent": "pesan_menu", "order_draft": rule, "needs_manual_input": rule["needs_manual_input"]})

        t = time.time()
        try:
            raw = gemini.generate_json(prompts.order_prompt(sc["text"], menus), prompts.ORDER_SYSTEM, prompts.ORDER_SCHEMA)
            llm = _finish(_validate_llm_output(raw, menus))
            g_ok, g_why = check(sc["expect"], {"intent": "pesan_menu", "order_draft": llm, "needs_manual_input": llm["needs_manual_input"]})
            g_err = None
        except gemini.LLMError as exc:
            g_ok, g_why, g_err = None, exc.code, exc.code
        lat.append(time.time() - t)
        rows.append({"id": sc["id"], "kategori": sc["kategori"], "text": sc["text"],
                     "rule_ok": r_ok, "rule_note": r_why, "gemini_ok": g_ok, "gemini_note": g_why, "gemini_error": g_err})
        print(f"{sc['id']:>2} rule={'OK' if r_ok else 'X '} gemini={'ERR' if g_ok is None else ('OK' if g_ok else 'X ')} {sc['text']}")
        time.sleep(args.sleep)

    answered = [r for r in rows if r["gemini_ok"] is not None]
    per_cat = defaultdict(lambda: [0, 0, 0, 0])  # rule_ok, gemini_ok, gemini_answered, n
    for r in rows:
        c = per_cat[r["kategori"]]
        c[0] += r["rule_ok"]
        c[3] += 1
        if r["gemini_ok"] is not None:
            c[1] += r["gemini_ok"]
            c[2] += 1
    summary = {
        "model": get_settings().gemini_model,
        "file": args.file,
        "n": len(rows),
        "rule_correct": sum(r["rule_ok"] for r in rows),
        "gemini_answered": len(answered),
        "gemini_correct": sum(r["gemini_ok"] for r in answered),
        "gemini_errors": [r["gemini_error"] for r in rows if r["gemini_error"]],
        "rule_correct_on_same_subset": sum(r["rule_ok"] for r in answered),
        "latency_median_s": round(statistics.median(lat), 2),
        "latency_max_s": round(max(lat), 2),
        "per_category": {k: {"rule": f"{v[0]}/{v[3]}", "gemini": f"{v[1]}/{v[2]}"} for k, v in per_cat.items()},
    }

    out = ROOT / "reports"
    (out / f"{args.name}.json").write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [
        "# Perbandingan ekstraksi pesanan: Gemini vs rule parser",
        "",
        f"Model LLM: `{summary['model']}` · {summary['n']} skenario `{summary['file']}` · pengecekan sama dengan `run_evaluation.py`.",
        "",
        "| | Benar | Catatan |",
        "|---|---|---|",
        f"| Rule parser | {summary['rule_correct']}/{summary['n']} | deterministik, tanpa API |",
        f"| Gemini | {summary['gemini_correct']}/{summary['gemini_answered']} terjawab | {len(summary['gemini_errors'])} panggilan gagal ({', '.join(summary['gemini_errors']) or '-'}); rule parser pada subset yang sama: {summary['rule_correct_on_same_subset']}/{summary['gemini_answered']} |",
        "",
        f"Latensi Gemini: median {summary['latency_median_s']} s, maks {summary['latency_max_s']} s.",
        "",
        "| Kategori | Rule parser | Gemini |",
        "|---|---|---|",
        *[f"| {k} | {v['rule']} | {v['gemini']} |" for k, v in summary["per_category"].items()],
        "",
        "| # | Kategori | Teks | Rule | Gemini | Catatan Gemini |",
        "|---|---|---|---|---|---|",
        *[f"| {r['id']} | {r['kategori']} | {r['text']} | {'OK' if r['rule_ok'] else 'FAIL'} | "
          f"{'ERR' if r['gemini_ok'] is None else ('OK' if r['gemini_ok'] else 'FAIL')} | {r['gemini_note'] or ''} |" for r in rows],
    ]
    (out / f"{args.name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
