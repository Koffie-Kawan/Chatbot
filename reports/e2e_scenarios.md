# Uji End-to-End lewat Backend (2026-12-08 20:52)

Backend: `http://localhost:8085/api/v1` · AI: mode sesuai .env

## Ringkasan

| Kategori | Lulus |
|---|---|
| A. Pemesanan | 9/9 |
| B. Stok | 5/5 |
| C. Karyawan | 3/3 |
| E. Usaha (Pemilik) | 9/9 |
| F. Terkait tapi tidak didukung | 11/11 |
| G. Di luar konteks | 2/2 |
| D. Pencatatan (alur) | 5/5 |
| **Total** | **44/44** |

## D. Alur pencatatan (draft AI → simpan → stok → laporan)

| # | Langkah | Hasil | Detail |
|---|---|---|---|
| D1 | Kasir minta draft '2 kopsu jawa 1 amer an. Budi lt 3' | PASS | total draft 63000 |
| D2 | Kasir Konfirmasi → POST /orders (Tunai Rp70.000) | PASS | HTTP 201, kode TRX-261208-007, total 63000, kembalian 7000 |
| D3 | Pesanan muncul di daftar pesanan | PASS | sumber 'Chatbot', customer 'Budi' |
| D4 | Stok berkurang otomatis setelah dibayar | PASS | Susu UHT 4→3.8, Gula Aren 2→1.95, Biji Kopi 4→3.946 |
| D5 | Pemilik tanya 'omzet hari ini' sesudah transaksi | PASS | sebelum: Omzet hari ini tercatat Rp63.000 dari 2 transaksi lunas. Menu terlaris hari ini  → sesudah: Halo! Omzet Koffie Kawan hari ini tercatat Rp126.000 dari 3 transaksi lunas. Men |

## Detail skenario chat

| # | Kategori | Role | Pesan | Intent | Hasil | Catatan | Jawaban AI |
|---|---|---|---|---|---|---|---|
| 1 | A. Pemesanan | kasir | 2 kopsu jawa 1 amer an. Budi lt 3 | pesan_menu | PASS | sesuai | Draft pesanan atas nama Budi: ⏎ - 2x Kopi Susu Jawa = Rp42.000 ⏎ - 1x Americano = Rp21.000 ⏎ Total: Rp63.000 ⏎ Cek dulu ya, lalu tekan Konfirmasi untuk menyimpa |
| 2 | A. Pemesanan | kasir | pesanan rapat: 5 coffee latte, 3 long black, 2 matcha a/n Bu Sari | pesan_menu | PASS | sesuai | Draft pesanan atas nama Bu Sari: ⏎ - 5x Coffee Latte = Rp105.000 ⏎ - 3x Long Black = Rp63.000 ⏎ - 2x Matcha = Rp48.000 ⏎ Total: Rp216.000 ⏎ Cek dulu ya, lalu te |
| 3 | A. Pemesanan | kasir | kopi susu 2 | pesan_menu | PASS | sesuai | 'kopi susu' maksudnya yang mana? Kopi Susu Kawan / Kopi Susu Jawa / Kopi Susu Pisang ⏎ Cek dulu ya, lalu tekan Konfirmasi untuk menyimpan pesanan. |
| 4 | A. Pemesanan | kasir | yakult | pesan_menu | PASS | sesuai | Draft pesanan: ⏎ - 1x Yakult = Rp23.000 ⏎ Total: Rp23.000 ⏎ Cek dulu ya, lalu tekan Konfirmasi untuk menyimpan pesanan. |
| 5 | A. Pemesanan | kasir | capucino 2 sama chococino 1 | pesan_menu | PASS | sesuai | Draft pesanan: ⏎ - 2x Cappuccino = Rp42.000 ⏎ - 1x Chococinno = Rp24.000 ⏎ Total: Rp66.000 ⏎ Cek dulu ya, lalu tekan Konfirmasi untuk menyimpan pesanan. |
| 6 | A. Pemesanan | kasir | 1 americano sama 1 croissant | pesan_menu | PASS | sesuai | Draft pesanan: ⏎ - 1x Americano = Rp21.000 ⏎ Total: Rp21.000 ⏎ Tidak ada di menu: croissant. ⏎ Cek dulu ya, lalu tekan Konfirmasi untuk menyimpan pesanan. |
| 7 | A. Pemesanan | kasir | 2 kopsu jawa sama 1 bir | pesan_menu | PASS | sesuai | Draft pesanan: ⏎ - 2x Kopi Susu Jawa = Rp42.000 ⏎ Total: Rp42.000 ⏎ Tidak ada di menu: bir, minuman beralkohol (tidak dijual). ⏎ Cek dulu ya, lalu tekan Konfirm |
| 8 | A. Pemesanan | kasir | mau pesan dong | pesan_menu | PASS | dialihkan ke input manual | Maaf, saya belum bisa membaca pesanan itu. Silakan input manual di halaman Kasir, atau ketik ulang dengan nama menu yang jelas (contoh: 2 Kopi Susu Jawa). |
| 9 | A. Pemesanan | kasir | batalin pesanan budi tadi | di_luar_kemampuan | PASS | sesuai | Saya tidak bisa mengubah atau membatalkan pesanan yang sudah tersimpan. Silakan lakukan di halaman Pesanan, supaya stok dan laporan ikut tercatat dengan benar. |
| 10 | B. Stok | pemilik | stok apa yang menipis? | tanya_stok | PASS | sesuai | Halo Kak, berikut bahan yang stoknya sudah menipis hari ini: ⏎ - Sirup: sisa 2 botol (batas minimum 3) ⏎ - Susu UHT: sisa 4 kotak (batas minimum 5) ⏎  ⏎ Saran:  |
| 11 | B. Stok | kasir | susu uht tinggal berapa? | tanya_stok | PASS | sesuai | Stok Susu UHT saat ini tersisa 4 kotak (di bawah batas minimum 5 kotak) dan statusnya menipis.  ⏎  ⏎ Saran operasional: Segera lakukan restock sebelum jam opera |
| 12 | B. Stok | pemilik | stok cukup buat bikin berapa kopi susu kawan? | tanya_stok | PASS | sesuai | Stok saat ini cukup untuk membuat sekitar 40 gelas Kopi Susu Kawan, dengan bahan pembatas yaitu Susu UHT.  ⏎  ⏎ Saran operasional: Cek kembali stok Susu UHT di  |
| 13 | B. Stok | pemilik | bubuk matcha masih ada? | tanya_stok | PASS | sesuai | Halo! Maaf, bubuk matcha belum tercatat di data stok aplikasi kita, jadi jumlahnya belum bisa dicek.  ⏎  ⏎ Saran operasional: Mohon segera tambahkan bahan terse |
| 14 | B. Stok | pemilik | bahan apa yang harus dibeli besok? | tanya_stok | PASS | sesuai | Halo, stok bahan untuk besok yang perlu dibeli adalah: ⏎ - Sirup: 2 botol (minimum 3) ⏎ - Susu UHT: 4 kotak (minimum 5) ⏎  ⏎ Saran operasional: Segera lakukan p |
| 15 | C. Karyawan | pemilik | siapa karyawan yang hadir hari ini? | di_luar_kemampuan | PASS | sesuai | Data kehadiran dan jadwal karyawan belum dicatat di sistem Koffie Kawan, jadi saya belum bisa menjawabnya. Yang tercatat hanya nama kasir pada setiap transaksi; |
| 16 | C. Karyawan | pemilik | hari ini yang jaga kasir siapa? | di_luar_kemampuan | PASS | sesuai | Data kehadiran dan jadwal karyawan belum dicatat di sistem Koffie Kawan, jadi saya belum bisa menjawabnya. Yang tercatat hanya nama kasir pada setiap transaksi; |
| 17 | C. Karyawan | pemilik | berapa transaksi yang dilayani kasir bulan ini? | tanya_penjualan | PASS | sesuai | Periode: Desember 2026 (bulan ini). ⏎ Omzet: Rp153.000 dari 4 transaksi lunas. ⏎ Rata-rata per hari kerja (Senin-Jumat, 6 hari): Rp25.500. ⏎ Menu terlaris: 1. K |
| 18 | E. Usaha (Pemilik) | pemilik | omzet bulan ini berapa? | tanya_penjualan | PASS | sesuai | Omzet Koffie Kawan bulan Desember 2026 ini tercatat sebesar Rp153.000 dari 4 transaksi lunas, dengan rata-rata Rp25.500 per hari kerja (berdasarkan 6 hari). Men |
| 19 | E. Usaha (Pemilik) | pemilik | menu terlaris bulan ini apa? | tanya_penjualan | PASS | sesuai | Periode: Desember 2026 (bulan ini). ⏎ Omzet: Rp153.000 dari 4 transaksi lunas. ⏎ Rata-rata per hari kerja (Senin-Jumat, 6 hari): Rp25.500. ⏎ Menu terlaris: 1. K |
| 20 | E. Usaha (Pemilik) | pemilik | perbandingan qris sama tunai bulan ini | tanya_penjualan | PASS | sesuai | Berikut perbandingan metode pembayaran untuk bulan Desember 2026: ⏎  ⏎ - **Total Omzet:** Rp153.000 (dari 4 transaksi) ⏎ - **Tunai:** Rp69.000 ⏎ - **QRIS:** Rp8 |
| 21 | E. Usaha (Pemilik) | pemilik | modal per gelas kopi susu jawa berapa? | tanya_menu_resep | PASS | sesuai | Modal atau HPP bahan untuk satu gelas Kopi Susu Jawa adalah Rp6.235, dengan harga jual Rp21.000 dan margin kotor Rp14.765.  ⏎  ⏎ Saran operasional: Pastikan pen |
| 22 | E. Usaha (Pemilik) | pemilik | resep matcha apa aja? | tanya_menu_resep | PASS | sesuai | Halo! Ini standar resep Matcha per gelas untuk operasional kita: ⏎  ⏎ - Bubuk Matcha: 15 gr ⏎ - Susu UHT: 120 ml ⏎ - Gula Pasir: 15 gr ⏎ - Es Batu: 120 gr ⏎ - G |
| 23 | E. Usaha (Pemilik) | pemilik | harga extra espresso berapa? | tanya_menu_resep | PASS | sesuai | Harga Extra Espresso adalah Rp4.000 per gelas.  ⏎  ⏎ Saran operasional: Pastikan kasir selalu menawarkan *extra shot* ini kepada pelanggan yang memesan kopi sus |
| 24 | E. Usaha (Pemilik) | pemilik | menu non kopi apa aja? | tanya_menu_resep | PASS | sesuai | Menu non-kopi terdiri dari Yakult, Mango Yakult, Lychee Yakult, Kiwi Yakult, Choco Banana, Choco Hazelnut, Choco Origin, Chococinno, Choco Pandan, Redvelvet, Ma |
| 25 | E. Usaha (Pemilik) | pemilik | harga beli susu uht berapa? | tanya_menu_resep | PASS | sesuai | Susu UHT: dibeli per Kotak (isi 1000 ml) seharga Rp18.000. |
| 26 | E. Usaha (Pemilik) | kasir | omzet bulan ini berapa? | tanya_penjualan | PASS | sesuai | Maaf, data penjualan dan omzet hanya bisa dilihat oleh Pemilik. |
| 27 | F. Terkait tapi tidak didukung | pemilik | berapa gaji karyawan bulan ini? | di_luar_kemampuan | PASS | sesuai | Data gaji dan penggajian karyawan belum dicatat di sistem, jadi saya belum bisa menghitungnya. Yang tersedia: omzet, menu terlaris, stok, dan HPP per menu. |
| 28 | F. Terkait tapi tidak didukung | pemilik | jadwal shift karyawan minggu depan gimana? | di_luar_kemampuan | PASS | sesuai | Jadwal shift karyawan belum dicatat di sistem (fitur kehadiran/jadwal belum termasuk MVP), jadi belum bisa saya jawab. |
| 29 | F. Terkait tapi tidak didukung | pemilik | supplier susu paling murah di mana? | di_luar_kemampuan | PASS | sesuai | Data supplier belum ada di sistem. Yang tercatat hanya harga beli tiap bahan (dari data Excel), misalnya tanya "harga beli susu uht berapa?" atau "resep matcha  |
| 30 | F. Terkait tapi tidak didukung | pemilik | harga kopi di kedai sebelah berapa? | di_luar_kemampuan | PASS | sesuai | Saya belum punya data harga atau penjualan kedai lain, karena sistem hanya mencatat transaksi Koffie Kawan sendiri. |
| 31 | F. Terkait tapi tidak didukung | pemilik | berapa pajak yang harus aku bayar bulan ini? | di_luar_kemampuan | PASS | sesuai | Perhitungan pajak belum termasuk fitur sistem, dan saya tidak mau menebak angka pajak. Gunakan laporan keuangan di menu Laporan sebagai dasar, lalu konsultasika |
| 32 | F. Terkait tapi tidak didukung | pemilik | prediksi penjualan besok berapa? | di_luar_kemampuan | PASS | sesuai | Chat asisten tidak membuat prediksi penjualan, supaya tidak ada angka yang dikarang. Prediksi kebutuhan stok dari tim Data Science tersedia di halaman Stok (kol |
| 33 | F. Terkait tapi tidak didukung | pemilik | tambahin menu baru es kopi gula aren harga 18 ribu | di_luar_kemampuan | PASS | sesuai | Saya hanya bisa membaca data, tidak bisa mengubahnya. Untuk menambah menu, mengubah harga, atau menonaktifkan menu, buka halaman Kelola Menu (khusus Pemilik). |
| 34 | F. Terkait tapi tidak didukung | pemilik | ubah harga matcha jadi 25 ribu | di_luar_kemampuan | PASS | sesuai | Saya hanya bisa membaca data, tidak bisa mengubahnya. Untuk menambah menu, mengubah harga, atau menonaktifkan menu, buka halaman Kelola Menu (khusus Pemilik). |
| 35 | F. Terkait tapi tidak didukung | pemilik | bikinin caption promo instagram buat kopi susu | di_luar_kemampuan | PASS | sesuai | Pembuatan konten promosi belum termasuk fitur sistem (fokus aplikasi: pesanan, stok, dan laporan). Saya bisa bantu memberi data pendukung, misalnya menu terlari |
| 36 | F. Terkait tapi tidak didukung | pemilik | berapa keuntungan bersih bulan ini? | di_luar_kemampuan | PASS | sesuai | Laba bersih belum bisa dihitung karena biaya operasional (sewa, gaji, listrik, dan lain-lain) belum dicatat di sistem. Yang bisa saya hitung: omzet (tanya "omze |
| 37 | F. Terkait tapi tidak didukung | pemilik | berapa jumlah pelanggan tetap kita? | di_luar_kemampuan | PASS | sesuai | Sistem sengaja tidak menyimpan data pribadi pelanggan (hanya nama panggilan di pesanan), jadi data pelanggan tetap belum tersedia. |
| 38 | G. Di luar konteks | pemilik | siapa presiden indonesia sekarang? | di_luar_konteks | PASS | sesuai | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pesanan, harga & resep menu, penjualan, dan stok bahan. |
| 39 | G. Di luar konteks | pemilik | jual bir gak? | di_luar_konteks | PASS | sesuai | Maaf, Koffie Kawan hanya menjual kopi dan minuman non-alkohol, jadi tidak ada minuman beralkohol. Kalau mau, saya bisa bantu cek menu kopi atau non-kopi yang te |
