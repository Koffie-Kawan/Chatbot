"""Jawaban pertanyaan bisnis (penjualan, stok, menu/HPP) dengan FUNGSI AGREGASI SEDERHANA.

Sesuai arahan mentor: tidak memakai forecasting/time series di chatbot. Semua angka dihitung
deterministik di sini dari data read-only yang dikirim backend; LLM hanya merangkai kalimat.

Sumber data (prioritas):
  1. context.summary  -> ringkasan yang sudah dihitung backend
  2. context.orders   -> daftar pesanan lunas, diagregasi di sini
  3. data contoh dari Excel UMKM (data/catalog.json) -> diberi label "data contoh"
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from app.catalog import bahan_info, load_catalog, recipe_by_menu_name
from app.preprocess import normalize

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
         "Oktober", "November", "Desember"]


def rp(n: float) -> str:
    return "Rp" + f"{round(n):,}".replace(",", ".")


# ------------------------------------------------------------------ periode
def parse_period(question: str, today: date) -> tuple[date, date, str]:
    q = normalize(question)
    if "hari ini" in q:
        return today, today, "hari ini"
    if "kemarin" in q:
        d = today - timedelta(days=1)
        return d, d, "kemarin"
    if "minggu lalu" in q:
        start = today - timedelta(days=today.weekday() + 7)
        return start, start + timedelta(days=6), "minggu lalu"
    if "minggu" in q or "pekan" in q:
        return today - timedelta(days=today.weekday()), today, "minggu ini"
    if "bulan lalu" in q:
        first = today.replace(day=1)
        prev_last = first - timedelta(days=1)
        return prev_last.replace(day=1), prev_last, f"{BULAN[prev_last.month - 1]} {prev_last.year}"
    for i, b in enumerate(BULAN):
        if re.search(rf"\b({b.lower()}|{b.lower()[:3]})\b", q):  # "oktober" atau "okt"
            year = today.year if i + 1 <= today.month else today.year - 1
            start = date(year, i + 1, 1)
            end = (date(year + (i == 11), (i + 1) % 12 + 1, 1) - timedelta(days=1))
            return start, end, f"{b} {year}"
    return today.replace(day=1), today, f"{BULAN[today.month - 1]} {today.year} (bulan ini)"


def working_days(start: date, end: date) -> int:
    """Jumlah hari kerja (Senin-Jumat). Koffie Kawan tutup Sabtu/Minggu.
    Keterbatasan: tanggal merah nasional belum dikurangkan (tidak ada kalender libur di data)."""
    n, d = 0, start
    while d <= end:
        n += d.weekday() < 5
        d += timedelta(days=1)
    return n


# ------------------------------------------------------------------ penjualan
def _parse_dt(v) -> date | None:
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _orders_from_catalog() -> list[dict]:
    """Transaksi contoh Excel -> bentuk order backend (1 baris = 1 order)."""
    return [{"createdAt": t["tanggal"], "paid": True, "paymentMethod": t["metode"], "total": t["total"],
             "source": t["melayani"], "items": [{"name": t["menu"], "qty": t["jumlah"]}]}
            for t in load_catalog()["transaksi_contoh"]]


def aggregate(orders: list[dict], start: date, end: date) -> dict:
    omzet, count = 0, 0
    per_metode: dict[str, int] = defaultdict(int)
    per_sumber: dict[str, int] = defaultdict(int)
    menu_qty: Counter = Counter()
    for o in orders:
        if not o.get("paid", True):
            continue  # hanya transaksi lunas (pesanan iseng/belum bayar tidak dihitung)
        d = _parse_dt(o.get("paidAt") or o.get("createdAt"))
        if d is None or not (start <= d <= end):
            continue
        total = int(o.get("total") or 0)
        omzet += total
        count += 1
        per_metode[o.get("paymentMethod") or "Lainnya"] += total
        per_sumber[o.get("source") or "Kasir"] += 1
        for it in o.get("items", []):
            menu_qty[it.get("name")] += int(it.get("qty") or 0)
    return {"omzet": omzet, "jumlah_transaksi": count, "per_metode": dict(per_metode),
            "per_sumber": dict(per_sumber), "top_menu": [{"nama": n, "qty": q} for n, q in menu_qty.most_common(5)]}


def sales_facts(question: str, context: dict, today: date) -> tuple[str, dict]:
    """Return (fakta_teks, data). Fakta ini yang diteruskan ke LLM / dipakai langsung sebagai fallback."""
    label_sumber = ""
    if context.get("summary"):
        s = context["summary"]
        label = s.get("periode", "periode berjalan")
        hk = s.get("hari_kerja")
    else:
        orders = context.get("orders")
        if orders is None:
            orders = _orders_from_catalog()
            label_sumber = " (data contoh dari Excel UMKM, Jan-Okt 2026)"
            # data contoh berada di masa lalu: geser "hari ini" ke tanggal transaksi terakhir
            last = max(_parse_dt(o["createdAt"]) for o in orders)
            today = min(today, last)
        start, end, label = parse_period(question, today)
        s = aggregate(orders, start, end)
        hk = working_days(start, end)

    q = normalize(question)
    lines = [f"Periode: {label}{label_sumber}."]
    if s["jumlah_transaksi"] == 0:
        if not context.get("summary") and start == end and start.weekday() >= 5:
            lines.append("Hari itu akhir pekan, kedai libur (buka Senin-Jumat), jadi tidak ada transaksi.")
            return "\n".join(lines), s
        lines.append("Belum ada transaksi lunas pada periode ini.")
        return "\n".join(lines), s
    lines.append(f"Omzet: {rp(s['omzet'])} dari {s['jumlah_transaksi']} transaksi lunas.")
    if hk:
        lines.append(f"Rata-rata per hari kerja (Senin-Jumat, {hk} hari): {rp(s['omzet'] / hk)}.")
    if s.get("per_metode") and re.search(r"qris|tunai|transfer|metode|bayar|cash", q):
        lines.append("Per metode bayar: " + ", ".join(f"{k} {rp(v)}" for k, v in s["per_metode"].items()) + ".")
    if s.get("top_menu"):
        top = s["top_menu"][:3]
        lines.append("Menu terlaris: " + ", ".join(f"{i + 1}. {m['nama']} ({m['qty']} gelas)" for i, m in enumerate(top)) + ".")
    if s.get("per_sumber") and re.search(r"chatbot|sumber|kasir", q):
        lines.append("Jumlah transaksi per sumber: " + ", ".join(f"{k} {v}" for k, v in s["per_sumber"].items()) + ".")
    return "\n".join(lines), s


# ------------------------------------------------------------------ stok
def _match_bahan(question: str, names: list[str]) -> list[str]:
    q = normalize(question)
    hits = [n for n in names if normalize(n) in q]
    if not hits:  # cocokkan kata kunci tunggal ("susu", "kopi", "gula"), kecuali kata itu bagian dari bahan lain
        known = [normalize(b) for b in bahan_info()]
        for n in names:
            core = [w for w in normalize(n).split(" ") if len(w) > 3]
            for w in core:
                if re.search(rf"\b{w}\b", q) and not any(k in q and k != normalize(n) and w in k for k in known):
                    hits.append(n)
                    break
    return hits


def _match_menu(question: str) -> dict | None:
    q = normalize(question)
    best = None
    for name, m in recipe_by_menu_name().items():
        if normalize(name) in q and (best is None or len(name) > len(best["nama"])):
            best = m
    return best


def portions_left(stock: list[dict], menu: dict) -> tuple[int | None, str | None]:
    """Berapa gelas menu bisa dibuat dari stok sekarang; bahan pembatas (bottleneck)."""
    info = bahan_info()
    stok_by = {s["nama"].lower(): s for s in stock}
    best, limiter = math.inf, None
    for r in menu.get("resep", []):
        s, b = stok_by.get(r["bahan"].lower()), info.get(r["bahan"].lower())
        if not s or not b or r["takaran"] <= 0:
            continue
        n = math.floor(float(s["stok"]) * b["isi_per_satuan"] / r["takaran"])
        if n < best:
            best, limiter = n, r["bahan"]
    return (None, None) if best is math.inf else (best, limiter)


def stock_facts(question: str, context: dict) -> str:
    stock = context.get("stock") or []
    if not stock:
        return "Data stok tidak dikirim oleh sistem, jadi kondisi stok belum bisa dicek."
    q = normalize(question)
    lines = []
    menu = _match_menu(question)
    asks_portion = re.search(r"cukup|berapa gelas|bisa bikin|bisa buat|sisa berapa|porsi", q)

    if menu and asks_portion:
        n, limiter = portions_left(stock, menu)
        if n is None:
            lines.append(f"Resep {menu['nama']} belum bisa dicocokkan dengan data stok.")
        else:
            lines.append(f"Stok saat ini cukup untuk sekitar {n} gelas {menu['nama']}; bahan pembatasnya {limiter}.")
        return "\n".join(lines)

    hits = _match_bahan(question, [s["nama"] for s in stock])
    info = bahan_info()
    # Bahan yang dikenal (resep Excel) tapi tidak ada di data stok -> jangan jawab dengan daftar lain
    stock_names = {normalize(s["nama"]) for s in stock}
    unknown_bahan = [b["nama"] for b in info.values()
                     if normalize(b["nama"]) in q and normalize(b["nama"]) not in stock_names]
    if unknown_bahan and not hits:
        return (f"{', '.join(unknown_bahan)} belum tercatat di data stok aplikasi, jadi jumlahnya belum bisa dicek. "
                f"Tambahkan bahan tersebut di halaman Stok agar bisa dipantau.")
    if hits:
        for h in hits[:3]:
            s = next(x for x in stock if x["nama"] == h)
            status = "MENIPIS (di bawah/sama dengan batas minimum)" if float(s["stok"]) <= float(s.get("min", 0)) else "aman"
            lines.append(f"{s['nama']}: {s['stok']:g} {s['satuan']} (minimum {float(s.get('min', 0)):g}) - {status}.")
            b = info.get(h.lower())
            if asks_portion and b:
                users = [m for m in recipe_by_menu_name().values() if any(r["bahan"] == b["nama"] for r in m["resep"])][:3]
                for m in users:
                    t = next(r["takaran"] for r in m["resep"] if r["bahan"] == b["nama"])
                    lines.append(f"  cukup untuk sekitar {math.floor(float(s['stok']) * b['isi_per_satuan'] / t)} gelas {m['nama']} (kalau hanya dipakai untuk menu ini).")
        return "\n".join(lines)

    low = [s for s in stock if float(s["stok"]) <= float(s.get("min", 0))]
    if not low:
        return f"Semua {len(stock)} bahan masih di atas batas minimum."
    lines.append(f"Ada {len(low)} bahan yang menipis (stok <= batas minimum):")
    lines += [f"- {s['nama']}: {float(s['stok']):g} {s['satuan']} (minimum {float(s.get('min', 0)):g})" for s in low]
    return "\n".join(lines)


def bahan_price_facts(question: str) -> str | None:
    """'harga beli susu uht berapa?' -> harga beli dari sheet Data Bahan Baku."""
    q = normalize(question)
    if not re.search(r"\b(harga|beli|modal|kulakan)\b", q):
        return None
    hits = [b for b in bahan_info().values() if re.search(rf"\b{re.escape(normalize(b['nama']))}\b", q)]
    if not hits:
        return None
    return "\n".join(f"{b['nama']}: dibeli per {b['satuan']} (isi {b['isi_per_satuan']:g} {b['satuan_resep']}) "
                     f"seharga {rp(b['harga_beli'])}." for b in hits[:3])


# ------------------------------------------------------------------ menu / HPP (fallback deterministik RAG)
def menu_facts(question: str, menus: list[dict]) -> str | None:
    m = _match_menu(question)
    if not m:
        return None
    live = next((x for x in menus if x["nama"].lower() == m["nama"].lower()), None)
    harga = int(live["harga"]) if live else m["harga"]
    q = normalize(question)
    if live is not None and not live.get("aktif", True):
        return f"{m['nama']} sedang dinonaktifkan di menu."
    if re.search(r"resep|bahan|takaran|komposisi|isi", q):
        return f"Resep {m['nama']} per gelas: " + "; ".join(f"{r['bahan']} {r['takaran']:g} {r['satuan']}" for r in m["resep"]) + "."
    if re.search(r"hpp|modal|margin|untung|laba|cost", q):
        return f"{m['nama']}: harga jual {rp(harga)}, HPP bahan {rp(m['hpp'])}, margin kotor {rp(harga - m['hpp'])} per gelas."
    return f"{m['nama']} harganya {rp(harga)} per gelas."


_RANK_WORDS = re.compile(r"\b(paling|ter(besar|kecil|tinggi|rendah|untung|banyak|sedikit)|ranking|peringkat|urut)")
_MARGIN_WORDS = re.compile(r"\b(margin|untung|keuntungan|laba|hpp|modal)(nya)?\b")


def margin_ranking_facts(question: str, menus: list[dict]) -> str | None:
    """'menu dengan margin paling besar apa?' -> peringkat dihitung dari resep x harga beli (bukan oleh LLM).

    Hanya aktif bila pertanyaan menanyakan peringkat margin/HPP dan TIDAK menyebut satu menu tertentu.
    """
    q = normalize(question)
    if not (_MARGIN_WORDS.search(q) and _RANK_WORDS.search(q)) or _match_menu(question):
        return None
    live = {x["nama"].lower(): x for x in menus}
    rows = []
    for name, m in recipe_by_menu_name().items():
        cur = live.get(name.lower())
        if cur is not None and not cur.get("aktif", True):
            continue
        if not m.get("hpp") or m.get("kategori") == "Add-on":
            continue
        harga = int(cur["harga"]) if cur else int(m["harga"])
        rows.append((m["nama"], harga, int(m["hpp"]), harga - int(m["hpp"])))
    if not rows:
        return None
    low = bool(re.search(r"\b(kecil|rendah|sedikit|terkecil|terendah|tersedikit|paling mahal modal)", q))
    by_hpp = "hpp" in q or "modal" in q
    key = (lambda r: r[2]) if by_hpp else (lambda r: r[3])
    # "modal paling besar" -> HPP tertinggi; "margin paling besar" -> margin tertinggi
    rows.sort(key=key, reverse=not low)
    label = ("HPP" if by_hpp else "margin kotor") + (" terendah" if low else " tertinggi")
    lines = [f"{i}. {n}: harga jual {rp(h)}, HPP {rp(c)}, margin kotor {rp(mg)} per gelas"
             for i, (n, h, c, mg) in enumerate(rows[:3], 1)]
    return f"3 menu dengan {label} (dihitung dari resep x harga beli bahan):\n" + "\n".join(lines)
