# Perbandingan ekstraksi pesanan: Gemini vs rule parser

Model LLM: `gemini-3.5-flash-lite` · 20 skenario `tests/orders_holdout.json` · pengecekan sama dengan `run_evaluation.py`.

| | Benar | Catatan |
|---|---|---|
| Rule parser | 14/20 | deterministik, tanpa API |
| Gemini | 19/20 terjawab | 0 panggilan gagal (-); rule parser pada subset yang sama: 14/20 |

Latensi Gemini: median 4.01 s, maks 12.36 s.

| Kategori | Rule parser | Gemini |
|---|---|---|
| koreksi | 0/2 | 2/2 |
| jumlah_kata | 2/3 | 2/3 |
| catatan | 2/2 | 2/2 |
| kalimat_panjang | 1/2 | 2/2 |
| slang | 2/2 | 2/2 |
| salah_ketik | 2/3 | 3/3 |
| add_on | 0/1 | 1/1 |
| tidak_dikenal | 2/2 | 2/2 |
| tidak_lengkap | 3/3 | 3/3 |

| # | Kategori | Teks | Rule | Gemini | Catatan Gemini |
|---|---|---|---|---|---|
| 1 | koreksi | 3 americano eh ralat jadi 2 aja | FAIL | OK | sesuai |
| 2 | koreksi | kopsu kawan 2, eh yang satu ganti kopsu jawa | FAIL | OK | sesuai |
| 3 | jumlah_kata | selusin kopi susu kawan buat rapat direksi | OK | OK | sesuai |
| 4 | jumlah_kata | matcha sepuluh gelas a/n Pak Hendra | OK | FAIL | customer 'Hendra' != 'Pak Hendra' |
| 5 | jumlah_kata | americano sama long black masing-masing 2 | FAIL | OK | sesuai |
| 6 | catatan | 2 coffee latte less sugar, 1 cappuccino panas, atas nama Sinta | OK | OK | sesuai |
| 7 | catatan | choco banana 1 esnya dikit, strawberry 1 no ice | OK | OK | sesuai |
| 8 | kalimat_panjang | mbak tolong dicatat ya, dari ruang rapat lantai 5 minta kopi susu jawa tiga, americano dua, sama satu matcha | OK | OK | sesuai |
| 9 | kalimat_panjang | buat bu ani: 1 redvelvet. buat pak joko: 2 kopsu pisang | FAIL | OK | sesuai |
| 10 | slang | amer 1 cappu 1 kopsu 1 | OK | OK | sesuai |
| 11 | slang | es kopsu jawa dua ya kak | OK | OK | sesuai |
| 12 | salah_ketik | 2 capuccinno 1 americanno | OK | OK | sesuai |
| 13 | salah_ketik | butterscoth 3 | OK | OK | sesuai |
| 14 | salah_ketik | 1 choco hazelnu sama 1 red velvet | FAIL | OK | sesuai |
| 15 | add_on | coffee latte 1 tambah extra shot espresso | FAIL | OK | sesuai |
| 16 | tidak_dikenal | 2 matcha sama 1 roti bakar | OK | OK | sesuai |
| 17 | tidak_dikenal | jus alpukat 1 | OK | OK | ditandai untuk dicek kasir |
| 18 | tidak_lengkap | yakult 2 | OK | OK | sesuai |
| 19 | tidak_lengkap | choco 2 | OK | OK | sesuai |
| 20 | tidak_lengkap | pesan kopi | OK | OK | ditandai untuk dicek kasir |
