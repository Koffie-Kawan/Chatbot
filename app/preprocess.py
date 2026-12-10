"""Preprocessing teks bahasa sehari-hari kasir/pemilik.

Dipakai SAMA PERSIS saat training (notebook / scripts/train_intent.py) dan saat inference,
agar tidak ada perbedaan distribusi fitur.
"""
from __future__ import annotations

import re

# Slang / singkatan / salah ketik umum -> bentuk baku. Kunci berupa 1 token.
SLANG = {
    "kopsu": "kopi susu", "kosu": "kopi susu", "kopsus": "kopi susu", "kopisusu": "kopi susu",
    "kawa": "kawan", "jowo": "jawa",
    "amer": "americano", "ameri": "americano", "americano": "americano", "amerikano": "americano",
    "lb": "long black", "longblack": "long black",
    "capu": "cappuccino", "cappu": "cappuccino", "capucino": "cappuccino", "cappucino": "cappuccino",
    "kapucino": "cappuccino", "kapucinno": "cappuccino",
    "late": "latte",
    "coklat": "choco", "cokelat": "choco", "coco": "choco", "cokla": "choco",
    "chococino": "chococinno", "cocosino": "chococinno",
    # catatan: "pisang" TIDAK dipetakan ke "banana" karena ada menu "Kopi Susu Pisang"
    "banan": "banana",
    "hazel": "hazelnut", "hazelnat": "hazelnut",
    "redvelved": "redvelvet", "redvel": "redvelvet",
    "macha": "matcha", "maca": "matcha", "mecha": "matcha",
    "stroberi": "strawberry", "strawbery": "strawberry", "strobery": "strawberry",
    "yakul": "yakult", "yakut": "yakult", "yakurt": "yakult",
    "mangga": "mango", "leci": "lychee", "lechee": "lychee",
    "karamel": "caramel", "caramell": "caramel",
    "vanila": "vanilla", "panila": "vanilla",
    "butterscot": "butterscotch", "butterskot": "butterscotch",
    "espreso": "espresso", "shot": "espresso",
    "sirop": "sirup", "syrup": "sirup",
    # kata umum
    "brp": "berapa", "brapa": "berapa", "bbrp": "beberapa", "gmn": "gimana", "gmna": "gimana",
    "yg": "yang", "sm": "sama", "dgn": "dengan", "utk": "untuk", "tlg": "tolong", "bln": "bulan",
    "hr": "hari", "hri": "hari", "mgg": "minggu", "omset": "omzet", "stock": "stok", "stoknya": "stok",
    "pesen": "pesan", "psn": "pesan", "mo": "mau", "pengen": "mau", "gk": "gak", "ga": "gak", "nggak": "gak",
    "tdk": "tidak", "aj": "aja", "gelas2": "gelas", "cupnya": "cup", "an": "atas nama", "a/n": "atas nama",
}

NUM_WORDS = {
    "satu": 1, "se": 1, "segelas": 1, "secangkir": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5,
    "enam": 6, "tujuh": 7, "delapan": 8, "sembilan": 9, "sepuluh": 10, "selusin": 12,
}

_PUNCT = re.compile(r"[^a-z0-9/\s]")
_SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    """lowercase, rapikan "2x"/"x2", hapus tanda baca, ganti slang ke bentuk baku."""
    s = str(text or "").lower()
    s = re.sub(r"\ba\s*/\s*n\b", " atas nama ", s)
    s = re.sub(r"\ban\.\s*", " atas nama ", s)
    s = re.sub(r"(\d+)\s*x\b", r"\1 ", s)
    s = re.sub(r"\bx\s*(\d+)", r" \1 ", s)
    s = re.sub(r"(\d+)(gelas|cup|pcs)\b", r"\1 \2", s)
    s = _PUNCT.sub(" ", s).replace("/", " ")
    tokens = [SLANG.get(t, t) for t in _SPACES.sub(" ", s).strip().split(" ") if t]
    return _SPACES.sub(" ", " ".join(tokens)).strip()


def words_to_numbers(text: str) -> str:
    return " ".join(str(NUM_WORDS[t]) if t in NUM_WORDS else t for t in text.split(" "))


def for_model(text: str, menu_names: list[str] | None = None) -> str:
    """Teks untuk classifier intent.

    Feature engineering: nama menu diganti token MENUITEM dan angka diganti NUM, sehingga model
    belajar POLA kalimat ("2 MENUITEM sama 1 MENUITEM") bukan menghafal nama menu tertentu.
    Menu baru yang ditambah Pemilik tetap terklasifikasi benar tanpa melatih ulang.
    """
    s = words_to_numbers(normalize(text))
    names = menu_names if menu_names is not None else _default_menu_names()
    for name in sorted({normalize(n) for n in names}, key=len, reverse=True):
        if name:
            s = re.sub(rf"\b{re.escape(name)}\b", " menuitem ", s)
    s = re.sub(r"\b\d+\b", " num ", s)
    return _SPACES.sub(" ", s).strip()


_MENU_CACHE: list[str] | None = None


def _default_menu_names() -> list[str]:
    global _MENU_CACHE
    if _MENU_CACHE is None:
        import json
        from pathlib import Path

        p = Path(__file__).resolve().parent.parent / "data" / "catalog.json"
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            # nama lengkap + pecahan khas ("kopi susu") agar penyebutan parsial juga ter-mask
            _MENU_CACHE = [m["nama"] for m in data["menus"]] + ["kopi susu", "yakult", "choco", "latte", "espresso"]
        except FileNotFoundError:
            _MENU_CACHE = []
    return _MENU_CACHE
