# Hasil 30 skenario Kasir/Pemilik + typo (tanpa LLM)

Dijalankan: `pytest tests/test_admin_scenarios.py`, mode tanpa Gemini (deterministik). Konteks: Jumat 30 Okt 2026, stok Susu UHT 4 (min 5), data penjualan = data dummy Excel.

| Set | Sebelum | Sesudah |
|---|---|---|
| 30 skenario pengembangan (`scenarios_admin.json`) | 23/30 | **30/30** |
| 10 skenario hold-out (`scenarios_admin_holdout.json`, dikunci sebelum dijalankan) | - | **9/10** |

Catatan jujur: 30 skenario pengembangan ditulis bersamaan dengan perbaikannya, jadi 30/30 terlalu optimistis. Angka yang lebih mewakili kondisi nyata adalah hold-out 9/10.

## Perbaikan yang membuat skenario lulus
- E3 `kehadran karyawan minggu ini` sebelumnya **dijawab dengan angka omzet**; sekarang ditolak jujur (belum dicatat di sistem).
- E1/E4: typo kata kehadiran/jadwal (`hdir`, `jdwal jagaa`) dikoreksi (`app/fuzzy.py`).
- A8: pesanan "buat peserta yang hadir rapat" tidak lagi ditolak sebagai pertanyaan kehadiran.
- A1/A6: rule parser mengenali `amerikno` dan tidak lagi menambah Yakult palsu dari `mango yakul ... lichee yakult`.
- B3: `bahan yang mau habis` kini dijawab daftar stok menipis.

## Hold-out (hasil satu kali jalan, tanpa perubahan kode)

| ID | Role | Teks | Hasil (intent, item) | Status |
|---|---|---|---|---|
| H1 | kasir | `tlg catet 3 kopsu kawn sm 1 log blak` | pesan_menu {'m1': 3, 'm17': 1} | lulus |
| H2 | kasir | `2 matca 1 strawbery a/n Dewi` | pesan_menu {'m14': 2, 'm15': 1} | lulus |
| H3 | kasir | `choco banan 2 aja kak` | pesan_menu {'m8': 2} | lulus |
| H4 | kasir | `stok gula aren msh ada gk` | tanya_stok  | lulus |
| H5 | pemilik | `susu uht tingal brp kotak` | tanya_stok  | GAGAL |
| H6 | pemilik | `omzet mingu ini brp` | tanya_penjualan  | lulus |
| H7 | pemilik | `yg paling laku bulan ini apa` | tanya_penjualan  | lulus |
| H8 | kasir | `omzett hr ini dong` | tanya_penjualan  | lulus |
| H9 | pemilik | `karyawan udh absn blm` | di_luar_kemampuan  | lulus |
| H10 | pemilik | `jadwl shif besok siapa` | di_luar_kemampuan  | lulus |

H5 gagal: `tingal` (typo "tinggal") tidak ada di kosakata koreksi, sehingga asisten menjawab "kurang paham" dan mengarahkan ke penulisan yang lebih jelas. Aman (tidak ada data salah) tetapi kurang membantu. Sengaja tidak diperbaiki agar set hold-out tetap bersih; perbaikan berikutnya diuji dengan set baru.

## 30 skenario pengembangan

| ID | Role | Teks | Hasil (intent, item) | Status |
|---|---|---|---|---|
| A1 | kasir | `2 kopsu jwa 1 amerikno an. Rudi` | pesan_menu {'m2': 2, 'm16': 1} | lulus |
| A2 | kasir | `satu kapucino sm dua lattee` | pesan_menu {'m18': 1, 'm19': 2} | lulus |
| A3 | kasir | `KOPSU JAWA 2 AN BUDI` | pesan_menu {'m2': 2} | lulus |
| A4 | kasir | `2  kopi   susu  jawa` | pesan_menu {'m2': 2} | lulus |
| A5 | kasir | `kopsu jawaaa 2` | pesan_menu {'m2': 2} | lulus |
| A6 | kasir | `mango yakul 2 sama lichee yakult 1` | pesan_menu {'m5': 2, 'm6': 1} | lulus |
| A7 | kasir | `americano 2 sm nasi goreng 1` | pesan_menu {'m16': 2} | lulus |
| A8 | kasir | `5 kopi susu jawa buat peserta yang hadir rapat` | pesan_menu {'m2': 5} | lulus |
| B1 | kasir | `stok apa yg menipiss` | tanya_stok  | lulus |
| B2 | pemilik | `STOK SUSU UHT MASIH BRP?` | tanya_stok  | lulus |
| B3 | kasir | `bahan yg mau habiss apa aja` | tanya_stok  | lulus |
| B4 | pemilik | `stookk susu uht` | tanya_stok  | lulus |
| C1 | pemilik | `omzt bulan ini brp?` | tanya_penjualan  | lulus |
| C2 | pemilik | `menu trlaris bulan ini` | tanya_penjualan  | lulus |
| C3 | pemilik | `PENJUALAN BULAN INI` | tanya_penjualan  | lulus |
| C4 | pemilik | `penjualn bulan ini sm qriss brp` | tanya_penjualan  | lulus |
| C5 | pemilik | `omset  bulan   ini` | tanya_penjualan  | lulus |
| C6 | pemilik | `pnjualan bulan ini gimana` | tanya_penjualan  | lulus |
| C7 | pemilik | `berapa omzzet bulan ini?` | tanya_penjualan  | lulus |
| D1 | kasir | `omzt bulan ini brp?` | tanya_penjualan  | lulus |
| D2 | kasir | `OMZET BULAN INI` | tanya_penjualan  | lulus |
| D3 | kasir | `penjualn kemarin brp` | tanya_penjualan  | lulus |
| E1 | pemilik | `siapa yg hdir hari ini?` | di_luar_kemampuan  | lulus |
| E2 | kasir | `absen hari ini siapa aj` | di_luar_kemampuan  | lulus |
| E3 | pemilik | `kehadran karyawan minggu ini` | di_luar_kemampuan  | lulus |
| E4 | pemilik | `jdwal jagaa minggu ini` | di_luar_kemampuan  | lulus |
| E5 | kasir | `siapa yg jaga hri ini` | di_luar_kemampuan  | lulus |
| E6 | pemilik | `ABSENSI KARYAWAN HARI INI` | di_luar_kemampuan  | lulus |
| F1 | kasir | `ada hadiah apa buat pelanggan?` | tanya_stok  | lulus |
| F2 | kasir | `stop dulu, kopsu jawa 2 aja` | pesan_menu {'m2': 2} | lulus |

Regresi: `run_evaluation.py --no-llm` tetap 29/30 dan out-of-scope 10/10; rule parser pada 20 hold-out pesanan tetap 14/20; akurasi intent 48 kalimat tulisan tangan tetap 44/48 (0,917) dengan koreksi typo.
