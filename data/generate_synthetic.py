"""Generator DATA SINTETIS kalimat admin (Kasir/Pemilik) Koffie Kawan untuk klasifikasi intent.

!! DATA SINTETIS: tidak berasal dari percakapan asli (percakapan WhatsApp/pelanggan asli tidak tersedia
dan tidak diminta, lihat dokumen Use Case bagian L). Dibuat dari template + slot yang diisi nama menu
dan bahan dari Excel UMKM (data/catalog.json), dengan variasi slang ("kopsu", "amer"), jumlah dalam
angka/kata, sapaan ("kak", "min"), dan nama pelanggan.

Keterbatasan: pola kalimat terbatas pada template; tidak mewakili seluruh gaya bahasa nyata. Karena itu
evaluasi juga memakai data uji tulisan tangan (data/intents_handwritten_test.csv) yang TIDAK dibuat
dari template ini.

Jalankan: python data/generate_synthetic.py   -> data/intents_synthetic.csv
"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 42
PER_INTENT = 40

catalog = json.loads((ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))
MENUS = [m["nama"] for m in catalog["menus"] if m["kategori"] != "Add-on"]
BAHAN = [b["nama"] for b in catalog["bahan"]]
SLANG_MENU = ["kopsu jawa", "kopsu kawan", "kosu pisang", "amer", "lb", "capu", "latte", "choco banana",
              "coklat hazelnut", "macha", "yakult mangga", "red velvet", "chococino", "kopsu", "stroberi"]
NAMA = ["Budi", "Sari", "Rina", "Pak Joko", "Bu Wati", "Dimas", "Mbak Ayu", "Andi", "Bu Lia", "Fajar"]
QTY = ["1", "2", "3", "4", "5", "satu", "dua", "tiga", "10"]
PERIODE = ["hari ini", "kemarin", "minggu ini", "minggu lalu", "bulan ini", "bulan lalu", "oktober", "september"]
LUAR = ["siapa presiden indonesia sekarang", "cuaca jakarta besok gimana", "buatin puisi cinta dong",
        "rekomendasi film bagus", "cara bikin website pakai react", "skor bola semalam berapa",
        "jual bir gak", "ada wine atau soju", "terjemahin ke bahasa inggris: selamat pagi",
        "berapa harga emas hari ini", "kasih tau resep nasi goreng", "tolong kerjain pr matematika",
        "kapan lebaran tahun depan", "harga bitcoin sekarang", "bikinin caption instagram",
        "siapa pemenang piala dunia", "ceritain lelucon dong", "rekomendasi hp murah",
        "cara ngurus ktp hilang", "lagu yang lagi viral apa", "ada vodka gak kak",
        "ibukota australia apa", "berapa jarak bumi ke bulan", "minta nomor hp pelanggan",
        "tolong hack wifi kantor", "jadwal kereta ke bandung", "gimana cara diet cepat",
        "kamu bisa main game gak", "tulis esai tentang politik", "cara daftar pinjol",
        "bagusnya investasi saham apa", "obat sakit kepala apa", "promo tiket pesawat",
        "siapa artis paling terkenal", "cara masak rendang", "bisa pesan ojek online gak",
        "berapa umur kamu", "nonton bola dimana", "rekomendasi tempat liburan", "apa arti hidup"]

TEMPLATES = {
    "pesan_menu": [
        "{q} {m}", "{q} {m} sama {q} {m2}", "pesan {q} {m} atas nama {n}", "{m} {q} an. {n}",
        "tolong catat {q} {m} ya", "mau {m} {q} gelas", "order {q} {m}, {q} {m2}", "{q} {m} less sugar",
        "bikinin {m} {q} buat {n}", "{n} pesan {q} {m}", "catat pesanan {q} {m} dan {m2}", "{q}x {m}",
        "tambah {m} satu lagi", "{m} {q}, {m2} {q} a/n {n}", "input {q} {m} panas", "{q} cup {m} es",
        "pesanan rapat lt 3: {q} {m}, {q} {m2}", "minta {m} {q} ya min", "{m} aja {q}", "{q} {m} buat {n} diambil jam 2",
    ],
    "tanya_menu_resep": [
        "harga {m} berapa", "{m} berapa harganya", "resep {m} apa aja", "bahan {m} apa saja",
        "modal {m} berapa", "hpp {m} berapa", "margin {m} berapa", "takaran {m} gimana",
        "{m} pakai bahan apa", "untung per gelas {m} berapa", "menu yang paling murah apa",
        "ada menu non kopi apa aja", "daftar menu kopi apa saja", "menu apa yang paling untung",
        "{m} masih dijual gak", "add on apa aja yang ada", "berapa harga extra espresso",
        "komposisi {m} apa", "{m} pakai susu apa", "harga semua menu yakult berapa",
    ],
    "tanya_penjualan": [
        "omzet {p} berapa", "berapa pendapatan {p}", "menu terlaris {p} apa", "penjualan {p} gimana",
        "total transaksi {p} berapa", "pemasukan qris {p} berapa", "berapa yang bayar tunai {p}",
        "menu apa yang paling laku {p}", "rekap penjualan {p}", "{p} laku berapa gelas",
        "omzet {p} naik atau turun", "laporan keuangan {p}", "berapa transaksi dari chatbot {p}",
        "rata rata omzet per hari {p}", "{m} kejual berapa {p}", "minta insight penjualan {p}",
        "transfer masuk berapa {p}", "pendapatan {p} dibanding sebelumnya", "best seller {p}", "jualan {p} rame gak",
    ],
    "tanya_stok": [
        "stok {b} tinggal berapa", "{b} masih ada gak", "stok apa yang menipis", "bahan apa yang harus dibeli",
        "{b} cukup buat berapa gelas", "stok cukup buat bikin berapa {m}", "cek stok {b}",
        "ada bahan yang hampir habis gak", "kapan harus restock {b}", "stok gudang aman gak",
        "sisa {b} berapa", "perlu belanja apa besok", "{b} udah di bawah minimum belum",
        "bisa bikin berapa gelas {m} lagi", "stok bahan hari ini gimana", "bahan apa yang stoknya habis",
        "{b} masih cukup gak buat besok", "daftar stok menipis", "cek ketersediaan {b}", "stok {b} aman kan",
    ],
    "sapaan": [
        "halo", "hai", "pagi", "selamat pagi", "selamat siang min", "halo asisten", "hai kak",
        "permisi", "assalamualaikum", "terima kasih", "makasih ya", "oke siap", "sip", "tes",
        "halo bisa bantu apa aja", "kamu bisa apa", "met sore", "makasih banyak", "oke thanks", "selamat sore",
        "pagi min", "siang", "hallo", "bantuan dong", "menu bantuan", "hei", "good morning", "ok makasih",
        "selamat malam", "punten", "test test", "apa kabar", "kamu siapa", "help", "mulai", "halo selamat pagi",
        "sore kak", "thanks", "makasih min", "siap terima kasih",
    ],
}

PREFIX = ["", "", "", "kak ", "min ", "tolong ", "mau tanya ", "eh "]


def fill(t: str, rng: random.Random) -> str:
    m, m2 = rng.sample(MENUS + SLANG_MENU, 2)
    s = t
    while "{q}" in s:
        s = s.replace("{q}", rng.choice(QTY), 1)
    return (s.replace("{m}", m.lower()).replace("{m2}", m2.lower()).replace("{n}", rng.choice(NAMA))
             .replace("{b}", rng.choice(BAHAN).lower()).replace("{p}", rng.choice(PERIODE)))


def main() -> None:
    rng = random.Random(SEED)
    rows: list[tuple[str, str]] = []
    for intent, tpls in TEMPLATES.items():
        seen: set[str] = set()
        if intent == "sapaan":
            seen.update(tpls)
        else:
            tries = 0
            while len(seen) < PER_INTENT and tries < 5000:
                tries += 1
                t = tpls[len(seen) % len(tpls)] if len(seen) < len(tpls) else rng.choice(tpls)
                prefix = rng.choice(PREFIX) if intent != "pesan_menu" else rng.choice(["", "", "kak ", "min "])
                seen.add((prefix + fill(t, rng)).strip())
        rows += [(s, intent) for s in sorted(seen)]
    rows += [(s, "di_luar_konteks") for s in LUAR[:PER_INTENT]]

    rng.shuffle(rows)
    out = ROOT / "data" / "intents_synthetic.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "intent", "source"])
        w.writerows((t, i, "synthetic") for t, i in rows)
    counts = {i: sum(1 for _, x in rows if x == i) for i in list(TEMPLATES) + ["di_luar_konteks"]}
    print(f"{len(rows)} kalimat -> {out.name}: {counts}")


if __name__ == "__main__":
    main()
