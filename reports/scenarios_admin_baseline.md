# Baseline 30 skenario admin/kasir (sebelum perbaikan, tanpa LLM)

Hasil: **23/30 lulus**. Gagal: A1, A6, A8, B3, E1, E3, E4.

| ID | Intent didapat | Item | Pelanggan | Awal balasan |
|---|---|---|---|---|
| A1 | pesan_menu | {'m2': 2} Rudi  | | Draft pesanan atas nama Rudi: - 2x Kopi Susu Jawa = Rp42.000 Total: Rp42.000 Tidak ada di  |
| A2 | pesan_menu | {'m18': 1, 'm19': 2}   | | Draft pesanan: - 1x Cappuccino = Rp21.000 - 2x Coffee Latte = Rp42.000 Total: Rp63.000 Cek |
| A3 | pesan_menu | {'m2': 2} Budi  | | Draft pesanan atas nama Budi: - 2x Kopi Susu Jawa = Rp42.000 Total: Rp42.000 Cek dulu ya,  |
| A4 | pesan_menu | {'m2': 2}   | | Draft pesanan: - 2x Kopi Susu Jawa = Rp42.000 Total: Rp42.000 Cek dulu ya, lalu tekan Konf |
| A5 | pesan_menu | {'m2': 2}   | | Draft pesanan: - 2x Kopi Susu Jawa = Rp42.000 Total: Rp42.000 Cek dulu ya, lalu tekan Konf |
| A6 | pesan_menu | {'m5': 2, 'm6': 1, 'm4': 1}   | | Draft pesanan: - 2x Mango Yakult = Rp46.000 - 1x Lychee Yakult = Rp23.000 - 1x Yakult = Rp |
| A7 | pesan_menu | {'m16': 2}   | | Draft pesanan: - 2x Americano = Rp42.000 Total: Rp42.000 Tidak ada di menu: nasi goreng. C |
| A8 | di_luar_kemampuan |    | | Data kehadiran dan jadwal karyawan belum dicatat di sistem Koffie Kawan, jadi saya belum b |
| B1 | tanya_stok |    | | Ada 1 bahan yang menipis (stok <= batas minimum): - Susu UHT: 4 Kotak (minimum 5) |
| B2 | tanya_stok |    | | Susu UHT: 4 Kotak (minimum 5) - MENIPIS (di bawah/sama dengan batas minimum). |
| B3 | tanya_stok |    | | Maaf, saya kurang paham maksudnya. Coba tulis lebih jelas, misalnya "2 Kopi Susu Jawa" unt |
| B4 | tanya_stok |    | | Susu UHT: 4 Kotak (minimum 5) - MENIPIS (di bawah/sama dengan batas minimum). |
| C1 | tanya_penjualan |    | | Periode: Oktober 2026 (bulan ini) (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp95 |
| C2 | tanya_penjualan |    | | Periode: Oktober 2026 (bulan ini) (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp95 |
| C3 | tanya_penjualan |    | | Periode: Oktober 2026 (bulan ini) (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp95 |
| C4 | tanya_penjualan |    | | Periode: Oktober 2026 (bulan ini) (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp95 |
| C5 | tanya_penjualan |    | | Periode: Oktober 2026 (bulan ini) (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp95 |
| C6 | tanya_penjualan |    | | Periode: Oktober 2026 (bulan ini) (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp95 |
| C7 | tanya_penjualan |    | | Periode: Oktober 2026 (bulan ini) (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp95 |
| D1 | tanya_penjualan |    | | Maaf, data penjualan dan omzet hanya bisa dilihat oleh Pemilik. |
| D2 | tanya_penjualan |    | | Maaf, data penjualan dan omzet hanya bisa dilihat oleh Pemilik. |
| D3 | tanya_penjualan |    | | Maaf, data penjualan dan omzet hanya bisa dilihat oleh Pemilik. |
| E1 | tanya_penjualan |    | | Maaf, saya kurang paham maksudnya. Coba tulis lebih jelas, misalnya "2 Kopi Susu Jawa" unt |
| E2 | di_luar_kemampuan |    | | Data kehadiran dan jadwal karyawan belum dicatat di sistem Koffie Kawan, jadi saya belum b |
| E3 | tanya_penjualan |    | | Periode: minggu ini (data contoh dari Excel UMKM, Sep-Okt 2026). Omzet: Rp165.000 dari 4 t |
| E4 | di_luar_konteks |    | | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes |
| E5 | di_luar_kemampuan |    | | Data kehadiran dan jadwal karyawan belum dicatat di sistem Koffie Kawan, jadi saya belum b |
| E6 | di_luar_kemampuan |    | | Data kehadiran dan jadwal karyawan belum dicatat di sistem Koffie Kawan, jadi saya belum b |
| F1 | tanya_stok |    | | Maaf, saya kurang paham maksudnya. Coba tulis lebih jelas, misalnya "2 Kopi Susu Jawa" unt |
| F2 | pesan_menu | {'m2': 2}   | | Draft pesanan: - 2x Kopi Susu Jawa = Rp42.000 Total: Rp42.000 Tidak ada di menu: stop dulu |

Catatan: E3 ("kehadran karyawan") dijawab dengan angka omzet, cacat paling serius. Grup C dan D sudah lulus sebelum perbaikan karena classifier n-gram karakter tahan typo; plan memperkirakan merah. Tidak ada harapan yang diubah.
