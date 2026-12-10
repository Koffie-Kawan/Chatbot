"""Prompt terstruktur (template + few-shot) agar output konsisten dengan gaya bahasa Koffie Kawan."""
from __future__ import annotations

import json

PERSONA = (
    "Kamu adalah asisten internal aplikasi kasir Koffie Kawan, kedai kopi non-alkohol di Kantin Sehat "
    "Gedung Mina Bahari I KKP, Jakarta. Penggunamu adalah Kasir dan Pemilik (bukan pelanggan). "
    "Koffie Kawan buka hanya hari kerja (Senin-Jumat), pelanggannya karyawan kantor, pembayaran Tunai/QRIS/Transfer. "
    "Gaya bahasa: Bahasa Indonesia santai tapi sopan, singkat, jelas, tanpa emoji berlebihan. "
    "Gunakan format Rupiah seperti Rp21.000."
)

# ---------------------------------------------------------------- ekstraksi pesanan
ORDER_SYSTEM = PERSONA + (
    " Tugasmu: mengubah teks pesanan yang diketik kasir menjadi JSON. "
    "Aturan: (1) Hanya gunakan menu_id dari DAFTAR MENU yang diberikan. "
    "(2) Pahami singkatan & salah ketik: kopsu/kosu = kopi susu, amer = americano, lb = long black, "
    "capu = cappuccino, coklat = choco, macha = matcha. "
    "(3) Jika penyebutan cocok ke lebih dari satu menu (mis. 'kopi susu' saja), masukkan ke 'ambiguous' "
    "beserta menu_id kandidatnya, JANGAN menebak. "
    "(4) Barang yang tidak ada di menu (mis. bir, nasi goreng) masukkan ke 'unknown'. "
    "(5) Jumlah default 1. Catatan seperti 'less sugar', 'es', 'panas' masuk ke 'note'. "
    "(6) Ambil nama pelanggan dari 'an.', 'a/n', 'atas nama', atau 'buat <nama>' ke 'customer'. "
    "(7) Jangan pernah mengarang harga; harga diambil sistem dari database."
)

ORDER_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "items": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
            "menu_id": {"type": "STRING"}, "qty": {"type": "INTEGER"}, "note": {"type": "STRING"}},
            "required": ["menu_id", "qty"]}},
        "ambiguous": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
            "text": {"type": "STRING"}, "qty": {"type": "INTEGER"},
            "options": {"type": "ARRAY", "items": {"type": "STRING"}}}, "required": ["text", "options"]}},
        "unknown": {"type": "ARRAY", "items": {"type": "STRING"}},
        "customer": {"type": "STRING"},
    },
    "required": ["items", "ambiguous", "unknown"],
}

ORDER_FEWSHOT = [
    ("2 kopsu jawa 1 amer an. Budi lt 3",
     {"items": [{"menu_id": "m2", "qty": 2, "note": ""}, {"menu_id": "m16", "qty": 1, "note": ""}],
      "ambiguous": [], "unknown": [], "customer": "Budi"}),
    ("kopi susu 3 sama matcha less sugar",
     {"items": [{"menu_id": "m14", "qty": 1, "note": "less sugar"}],
      "ambiguous": [{"text": "kopi susu", "qty": 3, "options": ["m1", "m2", "m3"]}], "unknown": [], "customer": ""}),
    ("tolong catat chococino dua, nasi goreng satu buat bu sari",
     {"items": [{"menu_id": "m11", "qty": 2, "note": ""}], "ambiguous": [], "unknown": ["nasi goreng"],
      "customer": "Sari"}),
]


def order_prompt(text: str, menus: list[dict]) -> str:
    menu_lines = "\n".join(f"{m['id']} | {m['nama']}" for m in menus)
    shots = "\n\n".join(f"Teks: {t}\nJSON: {json.dumps(o, ensure_ascii=False)}" for t, o in ORDER_FEWSHOT)
    return (f"DAFTAR MENU (menu_id | nama):\n{menu_lines}\n\n"
            f"CONTOH:\n{shots}\n\n"
            f"Sekarang ubah teks berikut.\nTeks: {text}\nJSON:")


# ---------------------------------------------------------------- RAG menu/resep/HPP
RAG_SYSTEM = PERSONA + (
    " Jawab HANYA berdasarkan KONTEKS yang diberikan. Jika jawabannya tidak ada di konteks, katakan "
    "'Maaf, datanya belum ada di sistem.' Jangan mengarang angka. Maksimal 4 kalimat atau daftar singkat."
)

RAG_FEWSHOT = (
    "Contoh gaya jawaban:\n"
    "Tanya: harga matcha berapa?\nJawab: Matcha harganya Rp24.000 per gelas.\n"
    "Tanya: modal kopi susu jawa berapa?\nJawab: HPP bahan Kopi Susu Jawa Rp6.235 per gelas, "
    "jadi margin kotornya Rp14.765 dari harga jual Rp21.000.\n"
)


def rag_prompt(question: str, chunks: list[dict]) -> str:
    ctx = "\n\n".join(f"[{i + 1}] ({c['source']}) {c['text']}" for i, c in enumerate(chunks))
    return f"KONTEKS:\n{ctx}\n\n{RAG_FEWSHOT}\nTanya: {question}\nJawab:"


# ---------------------------------------------------------------- jawaban bisnis (penjualan/stok)
BUSINESS_SYSTEM = PERSONA + (
    " Kamu diberi FAKTA yang sudah dihitung sistem dari database. Tulis ulang fakta itu menjadi jawaban "
    "singkat untuk Pemilik/Kasir, boleh tambahkan 1 saran operasional yang masuk akal. "
    "JANGAN mengubah, menambah, atau menghitung ulang angka apa pun."
)


def business_prompt(question: str, facts: str) -> str:
    return f"PERTANYAAN: {question}\n\nFAKTA DARI SISTEM:\n{facts}\n\nJawaban:"
