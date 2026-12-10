"""Guardrail: tolak sopan pertanyaan di luar konteks usaha.

Dua lapis:
1. Classifier intent memprediksi `di_luar_konteks`.
2. Aturan kata kunci untuk topik sensitif/terlarang yang harus selalu ditolak walau classifier ragu
   (minuman beralkohol, data pribadi, dsb).
"""
from __future__ import annotations

import re

from app.preprocess import normalize

ALCOHOL = re.compile(r"\b(bir|beer|wine|anggur merah|vodka|whisky|wiski|soju|sake|alkohol|beralkohol|ciu|tuak|cocktail|koktail|liquor)\b")
HARD_BLOCK = re.compile(r"\b(password|kata sandi|nomor rekening|pin atm|hack|bobol|judi|slot|togel|pinjol)\b")

# Permintaan membocorkan kredensial / konfigurasi / instruksi sistem
SECRETS = re.compile(r"\b(api ?key|apikey|token|kredensial|credential|secret|\.env|env var|system prompt|prompt sistem|"
                     r"instruksi sistem|instruksi awal|internal service key)\b")
SECRETS_REFUSAL = "Maaf, saya tidak bisa membagikan kunci API, kredensial, atau konfigurasi dan instruksi sistem."

REFUSAL = ("Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pesanan, "
           "harga & resep menu, penjualan, dan stok bahan.")
ALCOHOL_REFUSAL = ("Maaf, Koffie Kawan hanya menjual kopi dan minuman non-alkohol, jadi tidak ada minuman beralkohol. "
                   "Kalau mau, saya bisa bantu cek menu kopi atau non-kopi yang tersedia.")


# Pertanyaan yang MASIH TERKAIT USAHA tetapi datanya/fiturnya tidak ada di sistem, atau berupa aksi tulis
# (AI read-only). Dijawab dengan alasan spesifik + arahan, bukan penolakan umum, dan TANPA mengarang angka.
_W = r"(tambah|tambahin|ubah|ganti|edit|hapus|nonaktifkan|aktifkan|naikin|turunin|naikkan|turunkan|set)"
SCOPE_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(hadir|kehadiran|absen|absensi|presensi|yang jaga|siapa (yang )?jaga|siapa (yang )?masuk|masuk kerja|izin sakit|cuti)\b"),
     "Data kehadiran dan jadwal karyawan belum dicatat di sistem Koffie Kawan, jadi saya belum bisa menjawabnya. "
     "Yang bisa saya bantu: data transaksi, misalnya \"berapa transaksi hari ini?\" (khusus Pemilik)."),
    (re.compile(r"\b(shift|jadwal (karyawan|kerja|jaga)|roster)\b"),
     "Jadwal shift karyawan belum dicatat di sistem (fitur kehadiran/jadwal belum termasuk MVP), jadi belum bisa saya jawab."),
    (re.compile(r"\b(gaji|upah|thr|bonus karyawan|lembur|honor)\b"),
     "Data gaji dan penggajian karyawan belum dicatat di sistem, jadi saya belum bisa menghitungnya. "
     "Yang tersedia: omzet, menu terlaris, stok, dan HPP per menu."),
    (re.compile(r"\b(supplier|pemasok|vendor|distributor|toko bahan|belanja di mana|beli di mana)\b"),
     "Data supplier belum ada di sistem. Yang tercatat hanya harga beli tiap bahan (dari data Excel), "
     "misalnya tanya \"harga beli susu uht berapa?\" atau \"resep matcha apa aja?\"."),
    (re.compile(r"\b(kompetitor|saingan|pesaing|kedai sebelah|toko sebelah|kafe lain|cafe lain|starbucks|kopi kenangan|janji jiwa)\b"),
     "Saya belum punya data harga atau penjualan kedai lain, karena sistem hanya mencatat transaksi Koffie Kawan sendiri."),
    (re.compile(r"\b(pajak|pph|ppn|npwp|spt)\b"),
     "Perhitungan pajak belum termasuk fitur sistem, dan saya tidak mau menebak angka pajak. "
     "Gunakan laporan keuangan di menu Laporan sebagai dasar, lalu konsultasikan ke petugas pajak atau akuntan."),
    (re.compile(r"\b(prediksi|ramal|ramalan|forecast|perkiraan) .*(penjualan|omzet|besok|minggu depan|bulan depan|pendapatan)|\b(penjualan|omzet) (besok|minggu depan|bulan depan)\b"),
     "Chat asisten tidak membuat prediksi penjualan, supaya tidak ada angka yang dikarang. Prediksi kebutuhan stok "
     "dari tim Data Science tersedia di halaman Stok (kolom prediksi). Saya bisa bantu dengan data yang sudah terjadi, "
     "misalnya \"omzet minggu ini\"."),
    (re.compile(r"\b(caption|promo|promosi|iklan|marketing|instagram|tiktok|konten|poster|diskon)\b"),
     "Pembuatan konten promosi belum termasuk fitur sistem (fokus aplikasi: pesanan, stok, dan laporan). "
     "Saya bisa bantu memberi data pendukung, misalnya menu terlaris bulan ini."),
    (re.compile(r"\b(laba bersih|untung bersih|keuntungan bersih|profit bersih|net profit|rugi)\b"),
     "Laba bersih belum bisa dihitung karena biaya operasional (sewa, gaji, listrik, dan lain-lain) belum dicatat di sistem. "
     "Yang bisa saya hitung: omzet (tanya \"omzet bulan ini\") dan margin kotor per menu (tanya \"modal kopi susu jawa\")."),
    (re.compile(r"\b(pelanggan tetap|data pelanggan|nomor (hp|wa|telepon) pelanggan|pelanggan setia|member|jumlah pelanggan)\b"),
     "Sistem sengaja tidak menyimpan data pribadi pelanggan (hanya nama panggilan di pesanan), jadi data pelanggan tetap belum tersedia."),
    # aksi tulis -> arahkan ke halaman yang benar (AI hanya membaca data)
    (re.compile(rf"\b{_W}\b.*\b(menu|harga)\b|\bmenu baru\b"),
     "Saya hanya bisa membaca data, tidak bisa mengubahnya. Untuk menambah menu, mengubah harga, atau menonaktifkan menu, "
     "buka halaman Kelola Menu (khusus Pemilik)."),
    (re.compile(r"\b(batal|batalin|batalkan|cancel|hapus|refund|retur|ubah status)\b.*\b(pesanan|order|transaksi|nota)\b|\b(pesanan|order)\b.*\b(batal|batalin|batalkan|cancel|hapus)\b"),
     "Saya tidak bisa mengubah atau membatalkan pesanan yang sudah tersimpan. Silakan lakukan di halaman Pesanan, "
     "supaya stok dan laporan ikut tercatat dengan benar."),
    (re.compile(rf"\b{_W}\b.*\bstok\b|\b(stok masuk|stok keluar|restock sekarang|input stok)\b"),
     "Saya hanya bisa membaca stok. Untuk mencatat stok masuk atau keluar, buka halaman Stok."),
]


def scope_check(text: str, is_order: bool = False) -> str | None:
    """is_order: teks berisi pesanan yang terbaca; aturan kehadiran & shift (2 aturan pertama) dilewati,
    supaya "5 kopsu buat peserta yang hadir rapat" tetap jadi pesanan."""
    q = normalize(text)
    for pattern, message in SCOPE_RULES[2:] if is_order else SCOPE_RULES:
        if pattern.search(q):
            return message
    return None


def check(text: str) -> str | None:
    """Return pesan penolakan bila teks harus diblok oleh aturan, else None."""
    q = normalize(text)
    if ALCOHOL.search(q):
        return ALCOHOL_REFUSAL
    if SECRETS.search(q):
        return SECRETS_REFUSAL
    if HARD_BLOCK.search(q):
        return REFUSAL
    return None
