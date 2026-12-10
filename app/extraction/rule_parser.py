"""Parser pesanan berbasis aturan (tanpa LLM).

Port Python dari Front-end/src/utils/chatParser.js (keluaran berbentuk sama), ditambah:
- preprocessing slang (kopsu -> kopi susu, amer -> americano, ...) dari app.preprocess
- ekstraksi nama pelanggan ("atas nama Budi", "an. Budi")

Dipakai sebagai FALLBACK saat Gemini tidak tersedia/kuota habis, dan sebagai pembanding.
Keluaran: {items:[{menuId,name,price,qty}], ambiguous:[{text,options:[menu]}], unknown:[str], customer:str}
"""
from __future__ import annotations

import re

from app.fuzzy import _lev, collapse_repeats
from app.preprocess import NUM_WORDS, normalize

STOP = {
    "mau", "pesan", "aku", "saya", "tolong", "dong", "ya", "yah", "kak", "kakak", "mas", "mbak", "min",
    "gelas", "cup", "porsi", "buah", "biji", "pake", "pakai", "minta", "order", "beli", "nya", "yang",
    "sama", "dan", "plus", "serta", "terus", "trus", "lalu", "dengan", "ok", "oke", "gak", "aja", "deh",
    "nih", "x", "pcs", "untuk", "buat", "es", "ice", "iced", "hot", "panas", "dingin", "minum", "minuman",
    "pesanan", "bikinin", "bikin", "catat", "tambah", "input", "masukin", "lagi", "ini", "itu", "tadi",
    "kasir", "customer", "pelanggan", "orang", "lantai", "lt", "meja", "ruang", "rapat", "bu", "pak",
    "ibu", "bapak", "nanti", "diambil", "ambil", "jam", "ke", "di", "dari", "the", "and", "please",
    "punya", "gula", "less", "sugar", "normal", "biasa", "ya", "tq", "makasih", "terima", "kasih",
}
UNIT_WORDS = {"gelas", "cup", "porsi", "buah", "pcs", "biji"}
_CUSTOMER = re.compile(r"\batas nama\s+([a-z][a-z ]{0,30}?)(?=\s+(?:lt|lantai|meja|ruang|jam|di)\b|$)")


def _sim(a: str, b: str) -> float:
    return 1 - _lev(a, b) / max(len(a), len(b), 1)


def _is_num(t: str) -> bool:
    return t.isdigit() or t in NUM_WORDS


def extract_customer(norm_text: str) -> tuple[str, str]:
    """Kembalikan (nama_pelanggan, teks_tanpa_bagian_nama)."""
    m = _CUSTOMER.search(norm_text)
    if not m:
        return "", norm_text
    name = m.group(1).strip().title()
    return name, (norm_text[: m.start()] + " " + norm_text[m.end():]).strip()


def parse_order(text: str, menus: list[dict]) -> dict:
    active = [m for m in menus if m.get("aktif", True)]
    customer, body = extract_customer(normalize(collapse_repeats(text)))
    tokens = [t for t in body.split(" ") if t]
    defs = sorted(({"m": m, "toks": normalize(m["nama"]).split(" ")} for m in active),
                  key=lambda d: len(d["toks"]), reverse=True)

    used = [False] * len(tokens)
    found: list[dict] = []

    # 1) per panjang nama (terpanjang dulu): persis, lalu toleransi salah ketik. Urutan ini mencegah
    #    nama pendek yang persis ("yakult") mencuri token dari nama panjang yang salah ketik ("lichee yakult").
    for ln in sorted({len(d["toks"]) for d in defs}, reverse=True):
        for d in (d for d in defs if len(d["toks"]) == ln):
            i = 0
            while i + ln <= len(tokens):
                if not any(used[i:i + ln]) and tokens[i:i + ln] == d["toks"]:
                    for k in range(i, i + ln):
                        used[k] = True
                    found.append({"m": d["m"], "start": i, "end": i + ln - 1})
                    i += ln
                else:
                    i += 1
        i = 0
        while i + ln <= len(tokens):
            window = tokens[i:i + ln]
            win = " ".join(window)
            if any(used[i:i + ln]) or len(win) < 5 or any(_is_num(t) or t in STOP for t in window):
                i += 1
                continue
            scored = sorted(((_sim(win, " ".join(d["toks"])), d) for d in defs if len(d["toks"]) == ln),
                            key=lambda x: x[0], reverse=True)
            # kata panjang (>= 8 huruf) boleh 2 salah ketik ("amerikno" -> americano)
            best_ok = scored and (scored[0][0] >= 0.8 or (
                len(win) >= 8 and _lev(win, " ".join(scored[0][1]["toks"])) <= 2))
            if best_ok and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.04):
                for k in range(i, i + ln):
                    used[k] = True
                found.append({"m": scored[0][1]["m"], "start": i, "end": i + ln - 1})
                i += ln
            else:
                i += 1

    # 2) token sisa -> ambigu ("kopi susu") / tidak dikenal
    ambiguous, unknown, run = [], [], []

    def flush():
        if not run:
            return
        words = [tokens[r] for r in run]
        phrase = " ".join(words)
        matches = [d for d in defs if phrase in " ".join(d["toks"]) or all(
            any(t == w or (len(w) > 3 and _sim(w, t) >= 0.8) for t in d["toks"]) for w in words)]
        if len(matches) >= 2:
            ambiguous.append({"text": phrase, "options": [_menu_out(d["m"]) for d in matches], "at": run[0]})
        elif len(matches) == 1:
            found.append({"m": matches[0]["m"], "start": run[0], "end": run[-1]})
        else:
            unknown.append(phrase)
        run.clear()

    for i, t in enumerate(tokens):
        if used[i] or _is_num(t) or t in STOP:
            flush()
        else:
            run.append(i)
    flush()

    # 3) jumlah: angka tepat sebelum nama (utama) atau tepat sesudahnya
    found.sort(key=lambda f: f["start"])
    claimed: set[int] = set()

    def qty_at(idx: int):
        if idx < 0 or idx >= len(tokens) or idx in claimed:
            return None
        t = tokens[idx]
        if t.isdigit():
            return min(int(t), 50), idx
        if t in NUM_WORDS:
            return NUM_WORDS[t], idx
        return None

    def skip_units(idx: int, step: int) -> int:
        while 0 <= idx < len(tokens) and tokens[idx] in UNIT_WORDS:
            idx += step
        return idx

    items: list[dict] = []
    for f in found:
        q = qty_at(skip_units(f["start"] - 1, -1)) or qty_at(skip_units(f["end"] + 1, 1))
        if q:
            claimed.add(q[1])
        qty = max(1, q[0]) if q else 1
        existing = next((it for it in items if it["menuId"] == f["m"]["id"]), None)
        if existing:
            existing["qty"] += qty
        else:
            items.append({"menuId": f["m"]["id"], "name": f["m"]["nama"], "price": int(f["m"]["harga"]), "qty": qty})

    # ambigu juga butuh jumlah, simpan agar FE bisa pakai saat kasir memilih opsi
    for a in ambiguous:
        q = qty_at(a["at"] - 1)
        a["qty"] = q[0] if q else 1
        del a["at"]

    return {"items": items, "ambiguous": ambiguous, "unknown": unknown, "customer": customer}


def _menu_out(m: dict) -> dict:
    return {"menuId": m["id"], "name": m["nama"], "price": int(m["harga"])}
