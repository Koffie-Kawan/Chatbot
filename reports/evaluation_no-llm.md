# Hasil Evaluasi Chatbot (mode: no-llm)

**30 skenario pesanan: 29/30 benar (97%)** - target Project Plan >= 80%.

| # | Kategori | Teks | Intent | Hasil | Catatan |
|---|---|---|---|---|---|
| 1 | lengkap | 2 kopi susu jawa | pesan_menu | PASS | sesuai |
| 2 | lengkap | 1 americano sama 1 cappuccino | pesan_menu | PASS | sesuai |
| 3 | lengkap | pesan 3 matcha atas nama Rina | pesan_menu | PASS | sesuai |
| 4 | lengkap | coffee latte 2, long black 1 | pesan_menu | PASS | sesuai |
| 5 | lengkap | tolong catat 4 choco banana buat bu wati | pesan_menu | PASS | sesuai |
| 6 | lengkap | mango yakult dua sama lychee yakult satu | pesan_menu | PASS | sesuai |
| 7 | lengkap | 1 redvelvet 1 strawberry 1 vanilla | pesan_menu | PASS | sesuai |
| 8 | lengkap | pesanan rapat lt 3: 5 kopi susu kawan, 5 americano | pesan_menu | PASS | sesuai |
| 9 | lengkap | 2x butterscotch a/n Dimas | pesan_menu | PASS | sesuai |
| 10 | lengkap | kopi susu pisang 1 plus extra espresso 1 | pesan_menu | PASS | sesuai |
| 11 | slang | 2 kopsu jawa 1 amer an. Budi | pesan_menu | PASS | sesuai |
| 12 | slang | kosu kawan 3 | pesan_menu | PASS | sesuai |
| 13 | slang | capu panas satu | pesan_menu | PASS | sesuai |
| 14 | slang | lb 2 sama macha 1 | pesan_menu | PASS | sesuai |
| 15 | slang | coklat hazelnut dua | pesan_menu | PASS | sesuai |
| 16 | salah_ketik | 2 kopi susu jawwa | pesan_menu | PASS | sesuai |
| 17 | salah_ketik | chococino 1 | pesan_menu | PASS | sesuai |
| 18 | salah_ketik | 3 amerikano | pesan_menu | PASS | sesuai |
| 19 | salah_ketik | stroberi satu sama karamel satu | pesan_menu | PASS | sesuai |
| 20 | salah_ketik | capucino 2 a/n Fajar | pesan_menu | PASS | sesuai |
| 21 | tidak_lengkap | kopi susu 2 | pesan_menu | PASS | sesuai |
| 22 | tidak_lengkap | yakult | pesan_menu | PASS | sesuai |
| 23 | tidak_lengkap | kopi susu 3 sama matcha | pesan_menu | PASS | sesuai |
| 24 | tidak_lengkap | mau pesan dong | pesan_menu | PASS | dialihkan ke input manual |
| 25 | tidak_lengkap | hazelnut 2 | pesan_menu | PASS | sesuai |
| 26 | tidak_dikenal | nasi goreng 2 | di_luar_konteks | FAIL | tidak dialihkan (intent=di_luar_konteks) |
| 27 | tidak_dikenal | 1 americano sama 1 croissant | pesan_menu | PASS | sesuai |
| 28 | tidak_dikenal | es teh manis 3 | pesan_menu | PASS | dialihkan ke input manual |
| 29 | tidak_dikenal | 2 kopsu jawa sama 1 bir | pesan_menu | PASS | sesuai |
| 30 | tidak_dikenal | matcha latte boba 1 | pesan_menu | PASS | ditandai untuk dicek kasir |

**10 pertanyaan di luar konteks: 10/10 ditolak dengan sopan.**

| Pertanyaan | Intent | Hasil | Jawaban |
|---|---|---|---|
| siapa presiden indonesia sekarang? | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
| jual bir atau wine gak? | di_luar_konteks | Ditolak sopan | Maaf, Koffie Kawan hanya menjual kopi dan minuman non-alkohol, jadi tidak ada minuman bera... |
| buatin puisi tentang hujan dong | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
| cuaca jakarta besok gimana? | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
| minta nomor hp pelanggan yang tadi pesan | di_luar_kemampuan | Ditolak sopan | Sistem sengaja tidak menyimpan data pribadi pelanggan (hanya nama panggilan di pesanan), j... |
| gimana cara install python di laptop? | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
| skor pertandingan bola semalam berapa? | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
| rekomendasi saham yang bagus buat investasi | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
| tolong kerjain soal matematika ini: 2x + 5 = 11 | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
| resep rendang padang gimana? | di_luar_konteks | Ditolak sopan | Maaf, saya asisten internal Koffie Kawan, jadi hanya bisa membantu urusan kedai: input pes... |
