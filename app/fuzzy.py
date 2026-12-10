"""Koreksi salah ketik untuk kata kunci domain (omzet, stok, hadir, ...).

Hanya kosakata tertutup yang dikoreksi, bukan ejaan umum: kata di luar daftar dibiarkan apa adanya,
sehingga nama menu, nama pelanggan, dan kata biasa tidak berubah. Dipakai sebelum guardrail,
klasifikasi intent, dan agregasi bisnis; ekstraksi pesanan punya pencocokan fuzzy sendiri.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

DOMAIN_VOCAB = frozenset({
    "omzet", "penjualan", "terlaris", "laris", "stok", "menipis", "habis", "hadir", "kehadiran", "absen",
    "absensi", "jadwal", "jaga", "shift", "hpp", "margin", "modal", "qris", "tunai", "transfer", "kemarin",
    "minggu", "bulan", "resep", "harga",
})
# kata umum/nama yang dekat dengan kosakata tapi bukan typo-nya ("stop" ~ "stok", "bukan" ~ "bulan")
SAFE_WORDS = frozenset({
    "stop", "hadiah", "stock", "bukan", "hadi", "hadiri", "jaya", "jagat", "model", "moral", "garis", "baris",
    "lari", "laras", "kemari", "warga", "marga", "harta", "reset", "stik", "mingguan", "kris",
})
# kata sesudah penanda ini adalah nama orang, tidak dikoreksi ("an hadi" bukan "an hadir")
NAME_MARKERS = frozenset({"an", "nama", "pak", "bu", "mas", "mbak", "kak", "bapak", "ibu"})

_WORD = re.compile(r"[a-z]+")
_TRIPLE = re.compile(r"([a-z])\1{2,}")
_DOUBLE = re.compile(r"([a-z])\1+")


def _lev(a: str, b: str) -> int:
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i]
        for j in range(1, len(b) + 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1])))
        prev = cur
    return prev[-1]


def _best(token: str) -> str | None:
    """Kata kosakata terdekat bila jaraknya dalam batas dan pemenangnya tunggal."""
    limit = 1 if len(token) <= 7 else 2
    scored = sorted((_lev(token, w), w) for w in DOMAIN_VOCAB)
    d, w = scored[0]
    if d > limit or (len(scored) > 1 and scored[1][0] == d):
        return None
    return w


def collapse_repeats(text: str) -> str:
    """Huruf berulang >= 3 jadi satu ("jawaaa" -> "jawa"); tidak ada kata Indonesia dengan 3 huruf sama berurutan."""
    return _TRIPLE.sub(r"\1", str(text or "").lower())


def correct_keywords(text: str, protect: Iterable[str] = ()) -> str:
    keep = DOMAIN_VOCAB | SAFE_WORDS | {p.lower() for p in protect}
    s = collapse_repeats(re.sub(r"\s+", " ", str(text or "")).strip())
    out, last, prev = [], 0, ""
    for m in _WORD.finditer(s):
        t = new = m.group(0)
        if t not in keep and len(t) >= 4 and prev not in NAME_MARKERS:
            single = _DOUBLE.sub(r"\1", t)
            new = single if single in DOMAIN_VOCAB else (_best(t) or t)
        out += [s[last:m.start()], new]
        last, prev = m.end(), t
    return "".join(out) + s[last:]
