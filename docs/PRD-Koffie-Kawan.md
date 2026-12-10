# PRD — Aplikasi Manajemen Operasional Koffie Kawan

| | |
|---|---|
| **ID Tim** | A26-CS020 (Asah 2026, Dicoding × GoTo) |
| **UMKM** | Koffie Kawan — kedai kopi & minuman non-alkohol, Kantin Sehat Gedung Mina Bahari I KKP, Jakarta Pusat |
| **PIC UMKM** | Nur Afifah Azzahro (WA/offline: Senin–Jumat sekitar 09.00–10.00 dan 14.00) |
| **Versi / tanggal** | 1.0 — 10 Des 2026 (Minggu 4, demo ke PIC 7–13 Des) |
| **Penulis** | Dwiki Iqbal Khadafi (Next-Gen AI Engineer) |
| **Sumber** | Project Plan A26-CS020, Interview & Use Case UMKM (21 Okt 2026), Checklist Tech Stack, catatan mentor (`catatan hindari wa bisnis.txt`), chat tim Full-stack (10 Des 2026) |

> Dokumen ini menggabungkan semua aturan dan kewajiban dari sumber di atas. Jika ada beda antara sumber, bagian **13. Keputusan & deviasi** menjelaskan mana yang berlaku.

---

## 1. Ringkasan

Koffie Kawan mencatat pesanan di WhatsApp dan HP, stok di Excel, dan pembayaran (tunai/QRIS) terpisah. Akibatnya tidak ada nota dan laporan keuangan terpusat. Produk ini adalah **aplikasi web responsif (MVP)** untuk mencatat pesanan dan pembayaran, mencetak nota, mengelola stok, dan menampilkan laporan keuangan. Aplikasi dilengkapi **asisten AI (web chat) untuk admin** serta ringkasan penjualan dan prediksi kebutuhan stok dari data Excel UMKM.

Prototype ini **hanya untuk demonstrasi dan validasi**, bukan operasional produksi, dan hasil ujinya tidak diklaim sebagai dampak bisnis.

## 2. Masalah & latar belakang

1. Pesanan WhatsApp dicatat manual; saat ramai dicatat di HP. Tidak ada nota/struk.
2. Stok dicatat terpisah di Excel; belum ada laporan keuangan terpadu untuk tunai dan QRIS.
3. Menu baru tidak bisa langsung dijual karena harus dicek ke pelanggan (**di luar scope**).

Fakta usaha: berdiri 2020, dikelola owner + 1 penanggung jawab + 1 karyawan, **buka hanya hari kerja (Senin–Jumat)**, pelanggan hanya karyawan kantor dan tamu rapat sekitar. Produk: kopi susu Jawa gula aren, americano, coklat matcha, yakult (26 menu di data Excel).

## 3. Tujuan, non-tujuan, indikator keberhasilan

**Tujuan**
- G1. Pesanan, pembayaran, dan stok tercatat di satu sistem.
- G2. Nota dan laporan keuangan tunai/QRIS tersedia tanpa rekap manual.
- G3. Kasir mencatat pesanan lebih cepat lewat asisten AI (teks bebas → draft pesanan yang dikonfirmasi manusia).
- G4. Pemilik bisa bertanya omzet, menu terlaris, stok, dan HPP dalam bahasa sehari-hari.

**Non-tujuan**: integrasi WhatsApp, aplikasi mobile native, pembayaran QRIS otomatis (QRIS/transfer hanya dicatat), pengiriman, printer khusus, survei menu baru, pemesanan dari luar kantor, penggunaan data asli pelanggan.

**Indikator keberhasilan (validasi capstone)**
| ID | Indikator | Sumber |
|---|---|---|
| S1 | Alur pesanan → bayar (tunai/QRIS) → nota → stok berkurang → laporan berjalan end-to-end tanpa input ulang | Interview K, Plan F |
| S2 | Total laporan = hitungan manual transaksi uji per metode bayar | Plan B, F |
| S3 | Chatbot memproses benar ≥ 80% dari 30 skenario uji; sisanya dialihkan ke input manual | Plan B, F |
| S4 | Angka ringkasan penjualan sesuai Excel sumber; data tidak lengkap ditandai, proses tidak gagal | Plan F |
| S5 | Prediksi stok tampil di aplikasi, dibanding baseline, evaluasi terdokumentasi di notebook | Plan B, F |
| S6 | Demo ke PIC berjalan dan feedback terdokumentasi | Plan B |

## 4. Pengguna & peran

| Peran | Kebutuhan | Hak akses |
|---|---|---|
| **Pemilik** | Lihat laporan, ringkasan penjualan, prediksi stok, kelola menu/stok, tanya omzet/HPP ke asisten | Semua fitur |
| **Kasir** | Input pesanan (manual atau lewat asisten), catat pembayaran, cetak nota, lihat stok | Tanpa laporan keuangan dan tanpa data penjualan di asisten |

Peran selalu diambil dari **klaim JWT di backend**, tidak dari isi pesan atau body frontend.

## 5. Alur utama

```
Kasir/Pemilik login
  → input pesanan (form Kasir  ATAU  ketik di Asisten AI)
  → [Asisten] draft pesanan → kasir cek → Konfirmasi (human-in-the-loop)
  → pesanan tersimpan (belum memotong stok)
  → pembayaran tunai/QRIS/transfer dicatat → stok terpotong otomatis
  → nota dicetak dari browser
  → transaksi masuk laporan keuangan → Pemilik melihat ringkasan + prediksi stok
```

Aturan inti dari mentor: **AI read-only terhadap database**; stok hanya terpotong saat pembayaran selesai (mencegah pesanan iseng dan race condition); fokus asisten untuk **admin, bukan pelanggan**.

## 6. Kebutuhan fungsional

Prioritas: **W** = wajib, **T** = tambahan. Penanggung jawab mengikuti Project Plan.

### 6.1 Full-stack (Clara FS, Nibras FS)
| ID | Kebutuhan | Kriteria penerimaan | Pri |
|---|---|---|---|
| FR-01 | Login dua peran (Pemilik, Kasir) | Login benar berhasil; sandi salah ditolak; Kasir tidak bisa membuka laporan | W |
| FR-02 | Kelola menu | Menu bisa ditambah, diubah, dinonaktifkan; menu nonaktif tidak bisa dipesan | W |
| FR-03 | Catat pesanan & pembayaran | 2 Kopi Susu Jawa @Rp21.000 → Rp42.000 tersimpan, muncul di riwayat; jumlah kosong/tanpa metode bayar ditolak dengan pesan jelas | W |
| FR-04 | Nota cetak | Nota memuat item, total, metode bayar; bisa dicetak dari browser; fallback simpan PDF | W |
| FR-05 | Stok bahan | Stok masuk/keluar tercatat (`stock-logs`), berkurang otomatis saat bayar, penanda stok menipis, stok tidak cukup ditolak/ditandai | W |
| FR-06 | Laporan keuangan harian & periode | Total sama dengan hitungan manual per metode bayar | W |
| FR-07 | Antarmuka web & web chat responsif | Semua fitur dapat dipakai di browser HP dan komputer | W |
| FR-08 | Grafik tren penjualan & ekspor laporan | Dikerjakan setelah semua fitur wajib stabil; sesuai data laporan | T |

### 6.2 Data Science (Elsa DS, Nabila DS)
| ID | Kebutuhan | Kriteria penerimaan | Pri |
|---|---|---|---|
| FR-09 | Olah data Excel (menu, bahan, resep, transaksi) | Data siap pakai, ada data dictionary, label **data dummy** + keterbatasan | W |
| FR-10 | Ringkasan penjualan di aplikasi | Angka sama dengan hitung ulang Excel; data tidak lengkap ditandai | W |
| FR-11 | Model prediksi kebutuhan stok | Tampil di aplikasi; evaluasi di notebook; dibanding baseline; data kosong → pesan peringatan; hasil dinyatakan perkiraan awal | W |

### 6.3 Gen AI (Dwiki AI, Tahta AI)
| ID | Kebutuhan | Kriteria penerimaan | Pri |
|---|---|---|---|
| FR-12 | Klasifikasi intent (≥ 4 intent) untuk routing | Hold-out dan data tulisan tangan dilaporkan dengan macro-F1; model sederhana jadi baseline sebelum model lain | W |
| FR-13 | Ekstraksi pesanan → JSON draft (Kasir) | Memahami slang/typo ("kopsu" = kopi susu); menu ambigu **tidak ditebak**; harga & `menuId` dari DB; qty dibatasi 1–50 | W |
| FR-14 | Human-in-the-loop | Draft hanya tersimpan setelah kasir menekan Konfirmasi; tidak paham → `needs_manual_input` ke input manual | W |
| FR-15 | Jawaban bisnis (Pemilik) | Omzet, rata-rata per hari kerja, terlaris, per metode bayar, stok & porsi tersisa, HPP/margin; **angka dihitung Python, bukan LLM**; tanpa forecasting | W |
| FR-16 | RAG menu/resep/HPP | Generation + embedding + vector DB (ChromaDB); jawaban hanya dari konteks, menyertakan sumber | T |
| FR-17 | Guardrail | Tolak di luar konteks dengan sopan (uji ≥ 10 pertanyaan), alkohol, kredensial/prompt injection, aksi tulis (AI read-only), data penjualan untuk Kasir | W |
| FR-18 | Ketahanan LLM | Timeout, kuota 429, 503, input tidak valid → tetap `200` dengan `fallback_used: true` atau error jelas (400/401) | W |
| FR-19 | REST API FastAPI untuk backend | `POST /internal/v1/inference` + header `X-Internal-Service-Key`; Swagger `/docs`; dapat diakses online oleh backend | W |
| FR-20 | Riwayat Gen AI di database | Tabel `ai_chat_logs` terisi oleh backend setiap chat | T |
| FR-21 | Layanan Gen AI diakses lewat Backend, bukan langsung dari FE | FE hanya memanggil `/api/v1/ai/...` | T |

### 6.4 Penggunaan AI per peran

UMKM berisi 3 orang. **Owner dan penanggung jawab memakai peran Pemilik (admin), karyawan memakai peran Kasir.** Tidak ada peran ketiga.

| Peran | Dipakai AI untuk | Tidak dipakai AI untuk |
|---|---|---|
| **Kasir** (karyawan) | Ketik pesanan cepat menjadi draft lalu Konfirmasi; cek stok menipis dan sisa bahan; tanya menu, harga, resep | Omzet/penjualan (khusus Pemilik) |
| **Pemilik/admin** | Semua milik Kasir, ditambah omzet, rata-rata per hari kerja, menu terlaris, per metode bayar, HPP/margin, porsi tersisa | Mengubah data (AI read-only) |

Asisten harus tetap benar saat pengguna salah ketik (mis. `omzt`, `trlaris`, `kehadran`, `kopsu jawaaa`). Bukti: `reports/scenarios_admin_final.md`.

## 7. Kebutuhan non-fungsional

| ID | Kebutuhan |
|---|---|
| NFR-01 | **Dapat diakses publik** lewat browser (termasuk ponsel), di-deploy ke free tier |
| NFR-02 | Bahasa antarmuka dan jawaban: Indonesia santai-sopan; mata uang format Rupiah |
| NFR-03 | Latensi chat: Gemini dipotong 7 detik/panggilan, total < 30 detik (timeout backend); fallback non-LLM selalu tersedia |
| NFR-04 | Keamanan: kunci API hanya di env/secret (gitignore), akun tim bukan akun pribadi, tanpa kata sandi/data pribadi pelanggan |
| NFR-05 | Validasi input di batas sistem (backend schema validation, Pydantic di AI-service) |
| NFR-06 | Pesan jelas untuk status berhasil / gagal / sedang diproses di UI |
| NFR-07 | Mudah dipakai pelaku UMKM dengan panduan; menu dan layar dibuat sederhana, lebih sering memakai tombol/scan QR dibanding mengetik |
| NFR-08 | Kode dikelola di Git/GitHub; kontrak API disepakati sebelum pengembangan; dokumentasi API dapat dicoba |
| NFR-09 | Data dummy diberi label jelas beserta sumber dan keterbatasan |

## 8. Arsitektur & tech stack (kondisi aktual)

```
React+Vite (FE) ──JWT──> Go+Gin (BE, Postgres) ──X-Internal-Service-Key──> FastAPI (AI-service)
                                                                             ├ intent: TF-IDF char + LinearSVC
                                                                             ├ ekstraksi: Gemini JSON → fallback rule parser
                                                                             ├ RAG: Gemini embedding + ChromaDB
                                                                             └ bisnis: agregasi Python (read-only)
```

| Komponen | Project Plan (awal) | Aktual |
|---|---|---|
| Backend | Node.js/Express | **Go + Gin** (dikonfirmasi tim Full-stack) |
| Database | MySQL | **PostgreSQL** (+ migrasi SQL) |
| Frontend | React | React + Vite |
| LLM | Model bahasa via API | Gemini (`gemini-3.5-flash-lite`, cadangan `gemini-flash-lite-latest`; embedding `gemini-embedding-001`) |
| AI serving | FastAPI/Flask | FastAPI, deploy target Hugging Face Spaces |

## 9. Kontrak API

Tim Full-stack hanya butuh kontrak (key-value, format JSON, request/response); implementasi AI disusun tim AI, penyesuaian di sisi mereka. Kontrak teknis lengkap: `docs/API_CONTRACT.md` (repo Chatbot) dan `/docs` (Swagger).

- **AI-service**: `POST /internal/v1/inference`, body `{task, payload}`, respons `{success, result, error}`. `task`: `chat`, `extract_order`, `classify_intent`.
- **Intent**: `pesan_menu`, `tanya_menu_resep`, `tanya_penjualan`, `tanya_stok`, `sapaan`, `di_luar_konteks`, serta `di_luar_kemampuan` (urusan usaha yang datanya tidak ada di sistem).
- **Error**: `400` payload tidak valid, `401` key salah, `500` kesalahan layanan; kuota/timeout Gemini bukan error (tetap `200`, `fallback_used: true`).
- **Backend (Gin)**: `/api/v1/ai/inference` (sudah ada, FE menyusun context); `/api/v1/ai/chat` (diusulkan: backend menyusun context sendiri dari DB). Keduanya diterima; yang dipakai ditentukan saat penyesuaian tim Full-stack.

## 10. Data

| Data | Sumber | Catatan |
|---|---|---|
| `DATA_DUMMY_CAPSTONE_dengan resep.xlsx` (26 menu, 21 bahan, 112 baris resep, 50 transaksi Sep–Okt 2026) | Tim Data Science, dari menu hasil wawancara | **Data dummy**; data asli belum diberikan UMKM |
| Data intent sintetis (240 kalimat) + uji tulisan tangan (48 kalimat) | Tim AI | Sintetis, dengan keterbatasan gaya bahasa |
| Menu/stok/pesanan live | Database backend | Dikirim per request sebagai context |

Tidak digunakan: percakapan WhatsApp asli, data pelanggan asli, kata sandi apa pun. Bisnis hanya hari kerja, jadi preprocessing memperlakukan Sabtu/Minggu/hari merah sebagai libur dan rata-rata dihitung per hari kerja.

## 11. Rencana pengujian (dari Project Plan bagian F)

| Fitur | Cara uji | Hasil yang diharapkan | PJ |
|---|---|---|---|
| Login & peran | Login Pemilik & Kasir; sandi salah | Benar berhasil, salah ditolak, Kasir tak bisa buka laporan | Nibras |
| Pesanan/bayar/nota | 2 Kopi Susu Jawa Rp21.000; jumlah kosong; tanpa metode bayar | Rp42.000 tersimpan, nota benar, input kosong ditolak dengan pesan | Clara |
| Stok | Pesanan lalu cek stok; stok tidak cukup | Stok berkurang, penanda menipis muncul | Nibras |
| Laporan | Beberapa transaksi beda metode bayar vs hitung manual | Total sama | Nibras |
| Ringkasan penjualan | Bandingkan dengan hitung ulang Excel; data tak lengkap | Angka sesuai; data tak lengkap ditandai | Elsa |
| Prediksi stok | Data hold-out, periode tanpa transaksi | Masuk akal, dibanding baseline, data kosong → peringatan | Nabila |
| Chatbot | 30 skenario (tak lengkap, typo, menu tak dikenal) | ≥ 80% benar, sisanya ke input manual | Tahta, Dwiki |
| Alur utama | Chatbot & Kasir sampai laporan dan prediksi | Berjalan tanpa input ulang | Clara, Nibras |

Hasil uji dan masalah dicatat di spreadsheet bersama dan issue tracker GitHub; masalah diperbaiki lalu diuji ulang.

## 12. Pemetaan checklist Tech Stack → status (10 Des 2026)

Checklist `.xlsx` belum ada kotak yang dicentang. Status di bawah dari bukti repo; sisi Full-stack dan Data Science **belum diverifikasi penuh** oleh penulis.

**Gen AI (Main Quest)** — terpenuhi di AI-service: README masalah, model sesuai data DS, preprocessing, sumber data & library, fitur Gemini, perbandingan 3 model, REST API FastAPI.
**Gen AI (Side Quest)** — terpenuhi: keseimbangan kelas, tuning/augmentasi, uji hold-out + F1, RAG, intent ≥ 4, prompt terstruktur, tolak di luar konteks (10/10), penanganan kuota/input, Swagger, kontrak API. **Belum**: integrasi WhatsApp/Telegram (sengaja tidak dikerjakan sesuai mentor), riwayat Gen AI di DB (diserahkan ke Full-stack; SQL tabel `ai_chat_logs` ada di `docs/API_CONTRACT.md` §4), deploy online (menunggu akun HF tim).
**Full-stack** — terlihat di repo: FE/BE terpisah, Vite, Go+Gin `/api/v1/...`, Postgres, alur menu/bahan/pesanan/bayar/stok log. **Belum terlihat**: endpoint laporan keuangan dan prediksi di router backend; `ai_chat_logs`; deploy publik FE/BE belum terverifikasi.
**Data Science** — dummy data + knowledge sudah dipakai AI; notebook prediksi stok dan integrasi ke aplikasi **belum terverifikasi**.

## 13. Keputusan & deviasi

| # | Keputusan | Alasan |
|---|---|---|
| D1 | Chatbot untuk **admin (Kasir/Pemilik)**, bukan pelanggan | Arahan mentor; menyederhanakan risiko pesanan iseng. Berbeda dari Project Plan ("pelanggan memesan lewat chatbot"), perlu dikonfirmasi ke PIC saat demo |
| D2 | Tanpa WhatsApp | WA Business API belum tersedia; PIC sudah menyetujui web chat di minggu 1 |
| D3 | Tanpa forecasting di chatbot | Arahan mentor: pakai agregasi sederhana; prediksi stok tetap menjadi fitur DS terpisah (FR-11) |
| D4 | Backend Go+Gin (bukan Express) | Dikonfirmasi tim Full-stack; kontrak API santai, tim AI menyelesaikan layanan lalu Full-stack menyesuaikan |
| D5 | AI read-only; stok terpotong saat pembayaran | Hindari pesanan iseng dan race condition |
| D6 | Angka (harga, omzet, HPP) tidak pernah dari LLM | Cegah halusinasi |
| D7 | `pesan_menu` dipertahankan sebagai input cepat Kasir | Konfirmasi pengguna |
| D8 | **Kehadiran karyawan tidak dibuat**; asisten menolak jujur ("belum dicatat di sistem") | Tidak ada di Project Plan, tidak ada sumber data, AI read-only, dan dengan 3 orang kehadiran bisa dilihat langsung |

## 14. Jadwal

| Minggu | Target | Status |
|---|---|---|
| 1 (16–22 Nov) | Scope, desain, kontrak API disepakati | Selesai |
| 2 (23–29 Nov) | Backend, login, menu, pesanan; prototipe chatbot | Selesai (BE/AI) |
| 3 (30 Nov–6 Des) | Nota, stok, laporan, integrasi chatbot; evaluasi model | AI selesai & teruji; integrasi BE/FE sebagian |
| **4 (7–13 Des)** | **Uji menyeluruh, demo PIC, dokumentasi akhir** | **Berjalan** |

## 15. Risiko

| Risiko | Mitigasi | Cadangan | PJ |
|---|---|---|---|
| PIC kurang tersedia | Jadwalkan demo sejak awal | Video demo + formulir feedback | Clara |
| Data Excel terbatas | Model sederhana, nyatakan sebagai perkiraan awal | Data contoh | Elsa, Nabila |
| Salah paham chatbot / kuota Gemini | Konfirmasi sebelum simpan, input manual | Rule parser tanpa API | Dwiki, Tahta |
| Scope besar untuk 4 minggu | Prioritaskan wajib; chatbot dan analitik modul terpisah | Tunda tambahan | Clara, Nibras |
| Integrasi FE/BE/AI terlambat | Kontrak API + integrasi bertahap | Data contoh sementara | Nibras |
| Cetak nota beda di perangkat PIC | Cetak browser sederhana, uji beberapa perangkat | Simpan PDF | Clara |
| Kunci Gemini tim bocor atau kuota habis | `.env` gitignore, secret HF, fallback non-LLM | Rotasi key | Dwiki |

## 16. Deliverable akhir

Aplikasi web yang dapat diakses publik, kode sumber (3 repo), notebook analisis dan model, **panduan penggunaan**, catatan hasil uji, README per repo, rekaman/feedback demo PIC.

## 17. Pertanyaan terbuka

1. Perlu persetujuan PIC atas D1 (chatbot untuk admin)? Tanyakan di sesi demo.
2. Siapa pemilik endpoint `/api/v1/ai/chat` (BE menyusun context) vs tetap `/ai/inference` (FE menyusun)? Keputusan Full-stack.
3. Di mana prediksi stok ditampilkan dan dari endpoint mana (Nabila ↔ Nibras/Clara)?
4. URL deploy publik FE, BE, dan AI-service. AI-service: kode siap di repo `Koffie-Kawan/Chatbot`, `scripts/smoke_test.py` lulus 4/4 di lokal; deploy ke Hugging Face Spaces menunggu akun tim.
5. Apakah backend mengizinkan dua akun peran Pemilik (owner + penanggung jawab)? Keputusan Full-stack.
