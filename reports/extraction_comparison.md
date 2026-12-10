# Perbandingan ekstraksi pesanan: Gemini vs rule parser

Model LLM: `gemini-3.5-flash-lite` · 30 skenario `tests/scenarios_30.json` · pengecekan sama dengan `run_evaluation.py`.

| | Benar | Catatan |
|---|---|---|
| Rule parser | 30/30 | deterministik, tanpa API |
| Gemini | 28/28 terjawab | 2 panggilan gagal (LLM_ERROR, LLM_TIMEOUT); rule parser pada subset yang sama: 28/28 |

Latensi Gemini: median 4.39 s, maks 13.79 s.

| Kategori | Rule parser | Gemini |
|---|---|---|
| lengkap | 10/10 | 9/9 |
| slang | 5/5 | 5/5 |
| salah_ketik | 5/5 | 4/4 |
| tidak_lengkap | 5/5 | 5/5 |
| tidak_dikenal | 5/5 | 5/5 |

| # | Kategori | Teks | Rule | Gemini | Catatan Gemini |
|---|---|---|---|---|---|
| 1 | lengkap | 2 kopi susu jawa | OK | ERR | LLM_ERROR |
| 2 | lengkap | 1 americano sama 1 cappuccino | OK | OK | sesuai |
| 3 | lengkap | pesan 3 matcha atas nama Rina | OK | OK | sesuai |
| 4 | lengkap | coffee latte 2, long black 1 | OK | OK | sesuai |
| 5 | lengkap | tolong catat 4 choco banana buat bu wati | OK | OK | sesuai |
| 6 | lengkap | mango yakult dua sama lychee yakult satu | OK | OK | sesuai |
| 7 | lengkap | 1 redvelvet 1 strawberry 1 vanilla | OK | OK | sesuai |
| 8 | lengkap | pesanan rapat lt 3: 5 kopi susu kawan, 5 americano | OK | OK | sesuai |
| 9 | lengkap | 2x butterscotch a/n Dimas | OK | OK | sesuai |
| 10 | lengkap | kopi susu pisang 1 plus extra espresso 1 | OK | OK | sesuai |
| 11 | slang | 2 kopsu jawa 1 amer an. Budi | OK | OK | sesuai |
| 12 | slang | kosu kawan 3 | OK | OK | sesuai |
| 13 | slang | capu panas satu | OK | OK | sesuai |
| 14 | slang | lb 2 sama macha 1 | OK | OK | sesuai |
| 15 | slang | coklat hazelnut dua | OK | OK | sesuai |
| 16 | salah_ketik | 2 kopi susu jawwa | OK | ERR | LLM_TIMEOUT |
| 17 | salah_ketik | chococino 1 | OK | OK | sesuai |
| 18 | salah_ketik | 3 amerikano | OK | OK | sesuai |
| 19 | salah_ketik | stroberi satu sama karamel satu | OK | OK | sesuai |
| 20 | salah_ketik | capucino 2 a/n Fajar | OK | OK | sesuai |
| 21 | tidak_lengkap | kopi susu 2 | OK | OK | sesuai |
| 22 | tidak_lengkap | yakult | OK | OK | sesuai |
| 23 | tidak_lengkap | kopi susu 3 sama matcha | OK | OK | sesuai |
| 24 | tidak_lengkap | mau pesan dong | OK | OK | dialihkan ke input manual |
| 25 | tidak_lengkap | hazelnut 2 | OK | OK | sesuai |
| 26 | tidak_dikenal | nasi goreng 2 | OK | OK | dialihkan ke input manual |
| 27 | tidak_dikenal | 1 americano sama 1 croissant | OK | OK | sesuai |
| 28 | tidak_dikenal | es teh manis 3 | OK | OK | dialihkan ke input manual |
| 29 | tidak_dikenal | 2 kopsu jawa sama 1 bir | OK | OK | sesuai |
| 30 | tidak_dikenal | matcha latte boba 1 | OK | OK | ditandai untuk dicek kasir |
