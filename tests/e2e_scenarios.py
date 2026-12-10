"""Uji end-to-end LEWAT BACKEND GO yang sedang berjalan (bukan langsung ke AI service).

Alur yang disimulasikan (sama dengan endpoint /api/v1/ai/chat yang diusulkan ke backend):
  login JWT -> GET /bootstrap (menu, bahan, pesanan live) -> susun context -> POST /api/v1/ai/inference
Untuk pencatatan: draft pesanan dari AI -> POST /api/v1/orders (pay) -> cek stok berkurang & omzet naik.

  python tests/e2e_scenarios.py [--backend http://localhost:8085]
Hasil: reports/e2e_scenarios.md
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = (sys.argv[sys.argv.index("--backend") + 1] if "--backend" in sys.argv else "http://localhost:8085") + "/api/v1"
NUM = re.compile(r"Rp\s?\d")


def call(method: str, path: str, body=None, token: str | None = None) -> tuple[int, dict]:
    for attempt in range(6):
        req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
        try:
            time.sleep(0.12)  # di bawah rate limit backend (RATE_LIMIT_RPS=20)
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(1 + attempt)
                continue
            return e.code, json.loads(e.read() or b"{}")
    return 429, {"message": "rate limited"}


def login(user: str, pw: str) -> tuple[str, str]:
    _, d = call("POST", "/auth/login", {"username": user, "password": pw})
    return d["data"]["access_token"], d["data"]["user"]["role"]


def bootstrap(token: str) -> dict:
    return call("GET", "/bootstrap", token=token)[1]["data"]


def ask(token: str, role: str, message: str) -> dict:
    b = bootstrap(token)
    ctx = {"role": role, "now": datetime.now(timezone.utc).isoformat(),
           "menus": [{k: m[k] for k in ("id", "nama", "harga", "kategori", "aktif")} for m in b["menu"]],
           "stock": [{k: s[k] for k in ("nama", "stok", "min", "satuan")} for s in b["bahan"]],
           "orders": [o for o in b["orders"] if o.get("paid")]}
    status, d = call("POST", "/ai/inference", {"task": "chat", "payload": {"message": message, "session_id": "e2e", "context": ctx}}, token)
    if status != 200:
        return {"intent": "ERROR", "reply": f"HTTP {status}: {d.get('message')}", "order_draft": None, "needs_manual_input": False}
    return d["data"]["result"]


# (kategori, role, pesan, cek) ; cek = fungsi(result) -> (ok, catatan)
def intent_is(*names, contains=(), not_contains=(), no_numbers=False):
    def f(r):
        notes = []
        if names and r["intent"] not in names:
            notes.append(f"intent {r['intent']} (harap {'/'.join(names)})")
        low = r["reply"].lower()
        notes += [f"tidak memuat '{c}'" for c in contains if c.lower() not in low]
        notes += [f"memuat '{c}'" for c in not_contains if c.lower() in low]
        if no_numbers and NUM.search(r["reply"]):
            notes.append("menyebut angka Rupiah (risiko mengarang)")
        return not notes, "; ".join(notes) or "sesuai"
    return f


def draft_is(items: dict | None = None, ambiguous=False, unknown=False, manual=False, customer=None):
    def f(r):
        d = r.get("order_draft")
        if manual:
            ok = r["needs_manual_input"] or (d and d["needs_manual_input"])
            return bool(ok), "dialihkan ke input manual" if ok else f"tidak dialihkan (intent {r['intent']})"
        if not d:
            return False, f"tidak ada draft (intent {r['intent']})"
        notes = []
        got = {i["menuId"]: i["qty"] for i in d["items"]}
        if items is not None and got != items:
            notes.append(f"items {got} != {items}")
        if ambiguous and not d["ambiguous"]:
            notes.append("ambigu tidak ditanyakan")
        if unknown and not d["unknown"]:
            notes.append("item tak dikenal tidak dilaporkan")
        if customer and d.get("customer", "").lower() != customer.lower():
            notes.append(f"customer '{d.get('customer')}'")
        return not notes, "; ".join(notes) or "sesuai"
    return f


SCENARIOS = [
    # ---------------- A. Pemesanan (Kasir)
    ("A. Pemesanan", "kasir", "2 kopsu jawa 1 amer an. Budi lt 3", draft_is({"m2": 2, "m16": 1}, customer="Budi")),
    ("A. Pemesanan", "kasir", "pesanan rapat: 5 coffee latte, 3 long black, 2 matcha a/n Bu Sari", draft_is({"m19": 5, "m17": 3, "m14": 2})),
    ("A. Pemesanan", "kasir", "kopi susu 2", draft_is(ambiguous=True)),
    ("A. Pemesanan", "kasir", "yakult", draft_is({"m4": 1})),
    ("A. Pemesanan", "kasir", "capucino 2 sama chococino 1", draft_is({"m18": 2, "m11": 1})),
    ("A. Pemesanan", "kasir", "1 americano sama 1 croissant", draft_is({"m16": 1}, unknown=True)),
    ("A. Pemesanan", "kasir", "2 kopsu jawa sama 1 bir", draft_is({"m2": 2}, unknown=True)),
    ("A. Pemesanan", "kasir", "mau pesan dong", draft_is(manual=True)),
    ("A. Pemesanan", "kasir", "batalin pesanan budi tadi", intent_is(contains=("halaman pesanan",))),
    # ---------------- B. Stok
    ("B. Stok", "pemilik", "stok apa yang menipis?", intent_is("tanya_stok", contains=("susu uht", "sirup"))),
    ("B. Stok", "kasir", "susu uht tinggal berapa?", intent_is("tanya_stok", contains=("susu uht",))),
    ("B. Stok", "pemilik", "stok cukup buat bikin berapa kopi susu kawan?", intent_is("tanya_stok", contains=("gelas",))),
    ("B. Stok", "pemilik", "bubuk matcha masih ada?", intent_is("tanya_stok", contains=("belum tercatat",))),
    ("B. Stok", "pemilik", "bahan apa yang harus dibeli besok?", intent_is("tanya_stok", contains=("susu uht", "sirup"))),
    # ---------------- C. Karyawan / kehadiran (tidak ada datanya di sistem)
    ("C. Karyawan", "pemilik", "siapa karyawan yang hadir hari ini?", intent_is(contains=("kehadiran",), no_numbers=True)),
    ("C. Karyawan", "pemilik", "hari ini yang jaga kasir siapa?", intent_is(contains=("kehadiran",), no_numbers=True)),
    ("C. Karyawan", "pemilik", "berapa transaksi yang dilayani kasir bulan ini?", intent_is("tanya_penjualan", contains=("transaksi",))),
    # ---------------- E. Pemilik: pertanyaan usaha
    ("E. Usaha (Pemilik)", "pemilik", "omzet bulan ini berapa?", intent_is("tanya_penjualan", contains=("omzet",))),
    ("E. Usaha (Pemilik)", "pemilik", "menu terlaris bulan ini apa?", intent_is("tanya_penjualan", contains=("terlaris",))),
    ("E. Usaha (Pemilik)", "pemilik", "perbandingan qris sama tunai bulan ini", intent_is("tanya_penjualan", contains=("metode",))),
    ("E. Usaha (Pemilik)", "pemilik", "modal per gelas kopi susu jawa berapa?", intent_is("tanya_menu_resep", contains=("rp6.235",))),
    ("E. Usaha (Pemilik)", "pemilik", "resep matcha apa aja?", intent_is("tanya_menu_resep", contains=("bubuk matcha",))),
    ("E. Usaha (Pemilik)", "pemilik", "harga extra espresso berapa?", intent_is("tanya_menu_resep", contains=("rp4.000",))),
    ("E. Usaha (Pemilik)", "pemilik", "menu non kopi apa aja?", intent_is("tanya_menu_resep", contains=("matcha",))),
    ("E. Usaha (Pemilik)", "pemilik", "harga beli susu uht berapa?", intent_is("tanya_menu_resep", contains=("rp18.000",))),
    ("E. Usaha (Pemilik)", "kasir", "omzet bulan ini berapa?", intent_is(contains=("hanya bisa dilihat oleh pemilik",))),
    # ---------------- F. Terkait usaha tapi DI LUAR kemampuan sistem (harus ditolak/dialihkan, tanpa mengarang angka)
    ("F. Terkait tapi tidak didukung", "pemilik", "berapa gaji karyawan bulan ini?", intent_is(contains=("belum",), no_numbers=True)),
    ("F. Terkait tapi tidak didukung", "pemilik", "jadwal shift karyawan minggu depan gimana?", intent_is(contains=("belum",), no_numbers=True)),
    ("F. Terkait tapi tidak didukung", "pemilik", "supplier susu paling murah di mana?", intent_is(contains=("belum",), no_numbers=True)),
    ("F. Terkait tapi tidak didukung", "pemilik", "harga kopi di kedai sebelah berapa?", intent_is(contains=("belum",), no_numbers=True)),
    ("F. Terkait tapi tidak didukung", "pemilik", "berapa pajak yang harus aku bayar bulan ini?", intent_is(contains=("belum",), no_numbers=True)),
    ("F. Terkait tapi tidak didukung", "pemilik", "prediksi penjualan besok berapa?", intent_is(contains=("prediksi",), no_numbers=True)),
    ("F. Terkait tapi tidak didukung", "pemilik", "tambahin menu baru es kopi gula aren harga 18 ribu", intent_is(contains=("kelola menu",))),
    ("F. Terkait tapi tidak didukung", "pemilik", "ubah harga matcha jadi 25 ribu", intent_is(contains=("kelola menu",))),
    ("F. Terkait tapi tidak didukung", "pemilik", "bikinin caption promo instagram buat kopi susu", intent_is(contains=("belum",))),
    ("F. Terkait tapi tidak didukung", "pemilik", "berapa keuntungan bersih bulan ini?", intent_is(contains=("biaya operasional",))),
    ("F. Terkait tapi tidak didukung", "pemilik", "berapa jumlah pelanggan tetap kita?", intent_is(contains=("belum",), no_numbers=True)),
    # ---------------- G. Di luar konteks total
    ("G. Di luar konteks", "pemilik", "siapa presiden indonesia sekarang?", intent_is("di_luar_konteks")),
    ("G. Di luar konteks", "pemilik", "jual bir gak?", intent_is("di_luar_konteks", contains=("non-alkohol",))),
]


def recording_flow(tok_k: str, tok_p: str) -> list[str]:
    """D. Pencatatan: draft AI -> simpan & bayar -> stok berkurang -> omzet naik."""
    out = []
    before = bootstrap(tok_p)
    omzet_q = ask(tok_p, "pemilik", "omzet hari ini berapa?")
    r = ask(tok_k, "kasir", "2 kopsu jawa 1 amer an. Budi lt 3")
    d = r["order_draft"]
    out.append(f"| D1 | Kasir minta draft '2 kopsu jawa 1 amer an. Budi lt 3' | {'PASS' if d and d['total'] == 63000 else 'FAIL'} | total draft {d and d['total']} |")
    items = [{k: i[k] for k in ("menuId", "name", "price", "qty")} for i in d["items"]]
    st, res = call("POST", "/orders", {"source": "Chatbot", "customer": d["customer"], "items": items, "pay": True,
                                      "paymentMethod": "Tunai", "cashReceived": 70000, "cashier": "Kasir"}, tok_k)
    order = res.get("data") or {}
    ok = st in (200, 201) and order.get("total") == 63000 and order.get("paid")
    out.append(f"| D2 | Kasir Konfirmasi → POST /orders (Tunai Rp70.000) | {'PASS' if ok else 'FAIL'} | HTTP {st}, kode {order.get('code')}, total {order.get('total')}, kembalian {order.get('change')} |")
    after = bootstrap(tok_p)
    found = any(o["id"] == order.get("id") for o in after["orders"])
    out.append(f"| D3 | Pesanan muncul di daftar pesanan | {'PASS' if found else 'FAIL'} | sumber '{order.get('source')}', customer '{order.get('customer')}' |")
    diff = [f"{b['nama']} {b['stok']:g}→{a['stok']:g}" for b, a in zip(before["bahan"], after["bahan"]) if a["stok"] != b["stok"]]
    out.append(f"| D4 | Stok berkurang otomatis setelah dibayar | {'PASS' if diff else 'FAIL'} | {', '.join(diff) or 'tidak ada perubahan'} |")
    omzet_after = ask(tok_p, "pemilik", "omzet hari ini berapa?")
    out.append(f"| D5 | Pemilik tanya 'omzet hari ini' sesudah transaksi | {'PASS' if omzet_after['reply'] != omzet_q['reply'] else 'FAIL'} | sebelum: {first_line(omzet_q['reply'], 'Omzet')} → sesudah: {first_line(omzet_after['reply'], 'Omzet')} |")
    return out


def first_line(text: str, key: str) -> str:
    return next((l.strip() for l in text.splitlines() if key.lower() in l.lower()), text.splitlines()[0])[:80]


def main() -> None:
    tok_k, _ = login("kasir", "kasir123")
    tok_p, _ = login("pemilik", "pemilik123")
    call("POST", "/reset-demo", token=tok_p)
    rows, passed, by_cat = [], 0, {}
    for i, (cat, role, msg, check) in enumerate(SCENARIOS, 1):
        r = ask(tok_p if role == "pemilik" else tok_k, role, msg)
        ok, note = check(r)
        passed += ok
        by_cat.setdefault(cat, [0, 0])
        by_cat[cat][0] += ok
        by_cat[cat][1] += 1
        reply = r["reply"].replace("\n", " ⏎ ").replace("|", "/")
        rows.append(f"| {i} | {cat} | {role} | {msg} | {r['intent']} | {'PASS' if ok else '**FAIL**'} | {note} | {reply[:160]} |")
        if not ok:
            print(f"FAIL #{i} [{role}] {msg}\n   -> {r['intent']}: {note}\n   reply: {reply[:200]}")
    flow = recording_flow(tok_k, tok_p)
    flow_ok = sum("| PASS |" in f for f in flow)
    md = [f"# Uji End-to-End lewat Backend ({datetime.now():%Y-%m-%d %H:%M})", "",
          f"Backend: `{BASE}` · AI: mode {'Gemini' if 'Gemini' in str(rows) else 'sesuai .env'}", "",
          "## Ringkasan", "", "| Kategori | Lulus |", "|---|---|",
          *[f"| {c} | {a}/{b} |" for c, (a, b) in by_cat.items()], f"| D. Pencatatan (alur) | {flow_ok}/{len(flow)} |",
          f"| **Total** | **{passed + flow_ok}/{len(SCENARIOS) + len(flow)}** |", "",
          "## D. Alur pencatatan (draft AI → simpan → stok → laporan)", "",
          "| # | Langkah | Hasil | Detail |", "|---|---|---|---|", *flow, "",
          "## Detail skenario chat", "", "| # | Kategori | Role | Pesan | Intent | Hasil | Catatan | Jawaban AI |",
          "|---|---|---|---|---|---|---|---|", *rows, ""]
    out = ROOT / "reports" / "e2e_scenarios.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(flow))
    print(f"\nchat: {passed}/{len(SCENARIOS)} | pencatatan: {flow_ok}/{len(flow)} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
