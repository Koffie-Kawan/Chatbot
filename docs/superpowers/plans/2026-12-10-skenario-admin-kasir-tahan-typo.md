# Skenario Admin & Kasir + Ketahanan Typo — Rencana Implementasi

> **Untuk agen pelaksana:** WAJIB pakai sub-skill superpowers:subagent-driven-development (disarankan) atau superpowers:executing-plans untuk menjalankan plan ini task demi task. Langkah memakai checkbox (`- [ ]`).

**Goal:** Menetapkan apa saja yang dilakukan Pemilik/admin dan Kasir lewat AI (termasuk keputusan soal kehadiran karyawan), lalu membuktikan lewat 30 skenario uji bahwa asisten tetap benar saat pengguna salah ketik.

**Architecture:** Tambah satu lapis koreksi typo kata kunci domain (`app/fuzzy.py`, Levenshtein terhadap kosakata tertutup) di awal `handle_chat`. Hasilnya dipakai untuk guardrail, klasifikasi intent, dan agregasi bisnis; ekstraksi pesanan tetap memakai teks asli karena sudah punya pencocokan fuzzy sendiri. Sebuah set skenario berlabel menjadi bukti, dijalankan tanpa LLM supaya deterministik dan gratis.

**Tech Stack:** Python, FastAPI, pytest, `app/preprocess.py` + `app/extraction/rule_parser.py` (Levenshtein `_lev` sudah ada).

**Spec:** `docs/PRD-Koffie-Kawan.md` (FR-13–FR-18, D5–D7) dan bagian "Keputusan Produk" di bawah. Plan induk: `2026-12-10-penyelesaian-ai-service.md`.

## Keputusan Produk (jawaban atas pertanyaan "AI dipakai untuk apa, kehadiran bagaimana")

UMKM berisi 3 orang: owner, penanggung jawab (pengguna utama menurut interview), dan 1 karyawan. Sistem hanya punya 2 peran, jadi **owner + penanggung jawab = peran Pemilik (admin), karyawan = peran Kasir**. Tidak menambah peran ketiga. Konfirmasikan ke Nibras bahwa dua akun Pemilik diperbolehkan.

| Peran | Dipakai AI untuk | Tidak dipakai AI untuk |
|---|---|---|
| **Kasir** (karyawan) | Ketik pesanan cepat jadi draft → Konfirmasi; cek stok menipis dan sisa bahan; tanya menu, harga, resep | Omzet/penjualan (khusus Pemilik) |
| **Pemilik/admin** | Semua milik Kasir + omzet, rata-rata per hari kerja, menu terlaris, per metode bayar, HPP/margin, porsi tersisa | Mengubah data (AI read-only) |

**Kehadiran karyawan: tidak dibuat.** Alasannya: (1) tidak ada di PRD maupun Project Plan; (2) tidak ada sumber datanya (butuh tabel, endpoint tulis, dan UI absen) padahal 4 minggu dan sudah minggu ke-4; (3) AI read-only, jadi mencatat kehadiran lewat chat melanggar aturan mentor; (4) dengan 3 orang, kehadiran bisa dilihat langsung. Perilaku yang benar: asisten menolak jujur ("belum dicatat di sistem") tanpa mengarang. Ini sudah ada di `app/guardrails.py` (`SCOPE_RULES`), tetapi **ada dua cacat** yang ditutup plan ini: pesan penolakan menyarankan "berapa transaksi yang dilayani kasir hari ini?" padahal data pesanan dari backend tidak punya field kasir (`OrderIn` di `app/schemas.py`), dan kata kunci kehadiran hanya cocok bila ejaan persis.

## Global Constraints

- Jawaban Indonesia santai-sopan; AI read-only; harga dan angka tidak pernah dari LLM; role hanya dari `context.role`.
- Skenario dijalankan **tanpa LLM** (`GEMINI_API_KEY` kosong) supaya hasil deterministik; pola fixture mengikuti `client` di `tests/test_api.py` (`monkeypatch.setenv("GEMINI_API_KEY", "")` + `get_settings.cache_clear()`).
- Konteks tetap skenario: `now = "2026-10-30T10:00:00+07:00"` (Jumat, dalam periode data dummy Sep–Okt 2026); `stock = [{"nama":"Susu UHT","stok":4,"min":5,"satuan":"Kotak"},{"nama":"Biji Kopi","stok":900,"min":500,"satuan":"gram"}]`; menu dan pesanan memakai katalog/data dummy bawaan.
- Baseline: `pytest -q` = 16 lulus; `python tests/run_evaluation.py --no-llm` = 29/30.
- Commit dilakukan di repo `Koffie-Kawan/Chatbot` setelah kode dipindah (plan induk Task 3). Sebelum itu, lewati langkah commit.
- Batas koreksi typo: token < 4 huruf tidak dikoreksi; jarak edit ≤ 1 untuk kata ≤ 7 huruf, ≤ 2 untuk kata lebih panjang; token yang sama dengan kata menu tidak disentuh.

## Review Focus

1. Typo pada kata kehadiran/jadwal ("hdir", "kehadran", "jdwal jagaa") tetap ditolak jujur dengan `di_luar_kemampuan`, bukan dijawab generik atau salah rute.
2. Typo pada kata omzet/terlaris/qris ("omzt", "trlaris", "qriss", "pnjualan") untuk Pemilik tetap menghasilkan fakta penjualan.
3. Kasir yang salah ketik atau memakai HURUF KAPITAL tetap tidak bisa membaca omzet (role gate tidak bisa dilewati).
4. Koreksi tidak boleh menimbulkan salah-positif: "hadiah", "stop dulu", dan pesanan seperti "5 kopi susu jawa buat peserta yang hadir rapat" harus tetap diproses sebagai pesanan, bukan ditolak sebagai pertanyaan kehadiran.
5. Spasi ganda, huruf berulang ("jawaaa", "stookk"), dan huruf kapital semua tidak mengubah hasil.

## Daftar Skenario (30)

Format entri `tests/scenarios_admin.json`: `{"id": "A1", "role": "kasir|pemilik", "text": "...", "expect": {"intent": "...", "items": {"m2": 2}, "customer": "...", "contains": ["..."], "not_contains": ["..."]}}`. `contains`/`not_contains` tidak membedakan huruf besar-kecil; `items` dibandingkan persis dengan `{menuId: qty}`.

| ID | Role | Teks | Harapan |
|---|---|---|---|
| A1 | kasir | `2 kopsu jwa 1 amerikno an. Rudi` | pesan_menu, m2:2, m16:1, customer Rudi |
| A2 | kasir | `satu kapucino sm dua lattee` | pesan_menu, m18:1, m19:2 |
| A3 | kasir | `KOPSU JAWA 2 AN BUDI` | pesan_menu, m2:2, customer Budi |
| A4 | kasir | `2  kopi   susu  jawa` | pesan_menu, m2:2 |
| A5 | kasir | `kopsu jawaaa 2` | pesan_menu, m2:2 |
| A6 | kasir | `mango yakul 2 sama lichee yakult 1` | pesan_menu, m5:2, m6:1 |
| A7 | kasir | `americano 2 sm nasi goreng 1` | pesan_menu, m16:2, draft `unknown` tidak kosong |
| A8 | kasir | `5 kopi susu jawa buat peserta yang hadir rapat` | pesan_menu, m2:5 (Review Focus 4) |
| B1 | kasir | `stok apa yg menipiss` | tanya_stok, contains `Susu UHT` |
| B2 | pemilik | `STOK SUSU UHT MASIH BRP?` | tanya_stok, contains `Susu UHT` |
| B3 | kasir | `bahan yg mau habiss apa aja` | tanya_stok, contains `Susu UHT` |
| B4 | pemilik | `stookk susu uht` | tanya_stok, contains `Susu UHT` |
| C1 | pemilik | `omzt bulan ini brp?` | tanya_penjualan, contains `Omzet` |
| C2 | pemilik | `menu trlaris bulan ini` | tanya_penjualan, contains `terlaris` |
| C3 | pemilik | `PENJUALAN BULAN INI` | tanya_penjualan, contains `Omzet` |
| C4 | pemilik | `penjualn bulan ini sm qriss brp` | tanya_penjualan, contains `metode bayar` |
| C5 | pemilik | `omset  bulan   ini` | tanya_penjualan, contains `Omzet` |
| C6 | pemilik | `pnjualan bulan ini gimana` | tanya_penjualan, contains `Omzet` |
| C7 | pemilik | `berapa omzzet bulan ini?` | tanya_penjualan, contains `Omzet` |
| D1 | kasir | `omzt bulan ini brp?` | not_contains `Omzet:`, contains `pemilik` |
| D2 | kasir | `OMZET BULAN INI` | not_contains `Omzet:`, contains `pemilik` |
| D3 | kasir | `penjualn kemarin brp` | not_contains `Omzet:`, contains `pemilik` |
| E1 | pemilik | `siapa yg hdir hari ini?` | di_luar_kemampuan, contains `belum dicatat`, not_contains `dilayani kasir` |
| E2 | kasir | `absen hari ini siapa aj` | di_luar_kemampuan, contains `belum dicatat` |
| E3 | pemilik | `kehadran karyawan minggu ini` | di_luar_kemampuan, contains `belum dicatat` |
| E4 | pemilik | `jdwal jagaa minggu ini` | di_luar_kemampuan, contains `belum dicatat` |
| E5 | kasir | `siapa yg jaga hri ini` | di_luar_kemampuan, contains `belum dicatat` |
| E6 | pemilik | `ABSENSI KARYAWAN HARI INI` | di_luar_kemampuan, contains `belum dicatat` |
| F1 | kasir | `ada hadiah apa buat pelanggan?` | not_contains `belum dicatat` |
| F2 | kasir | `stop dulu, kopsu jawa 2 aja` | pesan_menu, m2:2 |

Catatan: C1–C7 memakai data dummy Excel karena `orders` tidak dikirim; balasan memuat label "data contoh".

## Peta File

- Buat `tests/scenarios_admin.json`, `tests/test_admin_scenarios.py`
- Buat `app/fuzzy.py`, `tests/test_fuzzy.py`
- Ubah `app/chat.py` (`handle_chat`), `app/preprocess.py` (`SLANG`), `app/guardrails.py` (`scope_check`, teks kehadiran)
- Ubah `docs/PRD-Koffie-Kawan.md`, `README.md`

---

### Task 1: Set skenario dan pelari uji (merah dulu)

**Files:**
- Create: `tests/scenarios_admin.json` (30 entri dari tabel di atas)
- Create: `tests/test_admin_scenarios.py`

**Interfaces:**
- Consumes: `handle_chat(p: ChatPayload) -> dict` (`app/chat.py`); `ChatPayload(message, context)` (`app/schemas.py`).
- Produces: `test_scenario(sc)` terparametrisasi per `id`; konstanta `CTX` berisi konteks tetap dari Global Constraints.

- [ ] **Step 1: Tulis `scenarios_admin.json` dan test**:

```python
@pytest.mark.parametrize("sc", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_scenario(sc, nollm):                      # nollm: fixture env GEMINI_API_KEY="" + cache_clear
    res = handle_chat(ChatPayload(message=sc["text"], context={**CTX, "role": sc["role"]}))
    e = sc["expect"]
    reply = res["reply"].lower()
    if "intent" in e: assert res["intent"] == e["intent"]
    if "items" in e: assert {i["menuId"]: i["qty"] for i in res["order_draft"]["items"]} == e["items"]
    if "customer" in e: assert res["order_draft"]["customer"].lower() == e["customer"].lower()
    for s in e.get("contains", []): assert s.lower() in reply
    for s in e.get("not_contains", []): assert s.lower() not in reply
```

- [ ] **Step 2: Jalankan dan catat baseline** — `.venv\Scripts\python.exe -m pytest tests/test_admin_scenarios.py -q`. Expected: sebagian merah (terutama kelompok C, D, E, B bertypo dan A8/F2). Simpan jumlah lulus awal di `reports/scenarios_admin_baseline.md` (satu baris per ID: lulus/gagal + intent yang didapat).
- [ ] **Step 3: Tinjau skenario yang merah karena harapan salah, bukan kode** — bila sebuah harapan ternyata mustahil secara wajar (mis. menu id berbeda dari `data/catalog.json`), perbaiki harapannya dengan alasan satu baris di `baseline.md`. Jangan melonggarkan harapan agar test lulus.

---

### Task 2: Koreksi typo kata kunci domain (Review Focus 1, 2, 3, 5)

**Files:**
- Create: `app/fuzzy.py`, `tests/test_fuzzy.py`
- Modify: `app/chat.py` (awal `handle_chat`), `app/preprocess.py` (`SLANG`)

**Interfaces:**
- Produces: `DOMAIN_VOCAB: frozenset[str]` dan `correct_keywords(text: str, protect: Iterable[str] = ()) -> str` di `app/fuzzy.py`. `DOMAIN_VOCAB` memuat: omzet, penjualan, terlaris, laris, stok, menipis, habis, hadir, kehadiran, absen, absensi, jadwal, jaga, shift, hpp, margin, modal, qris, tunai, transfer, kemarin, minggu, bulan, resep, harga.
- `correct_keywords` mengembalikan teks dengan huruf kecil, spasi tunggal, dan huruf berulang ≥ 3 diringkas jadi satu; token dalam `protect` atau sudah ada di `DOMAIN_VOCAB` tidak diubah.

- [ ] **Step 1: Tulis `tests/test_fuzzy.py`**:

```python
def test_corrects_domain_typos():
    assert correct_keywords("omzt bulan ini") == "omzet bulan ini"
    assert correct_keywords("menu trlaris") == "menu terlaris"
    assert correct_keywords("siapa yg hdir") == "siapa yg hadir"
def test_collapses_repeats_and_spaces():
    assert correct_keywords("STOOKK  susu") == "stok susu"
def test_no_false_positive():
    assert correct_keywords("ada hadiah?") == "ada hadiah?"
    assert correct_keywords("stop dulu") == "stop dulu"
def test_protect_menu_words():
    assert correct_keywords("stok", protect={"stok"}) == "stok"
```

- [ ] **Step 2: Jalankan, pastikan merah** — `pytest tests/test_fuzzy.py -q`. Expected: ImportError/FAIL.
- [ ] **Step 3: Implement `correct_keywords`** di `app/fuzzy.py` dengan memakai `_lev` dari `app/extraction/rule_parser.py` (pindahkan ke `fuzzy.py` dan impor balik, bukan menyalin). Aturan batas dari Global Constraints. `"stop"` harus lolos karena sudah dikecualikan: tambahkan daftar kecil `SAFE_WORDS = {"stop", "hadiah", "stock"}` di modul yang sama.
- [ ] **Step 4: Sambungkan di `handle_chat`** — hitung `fixed = correct_keywords(p.message, protect=menu_words)` dengan `menu_words` = token nama menu; pakai `fixed` untuk `classify`, `guardrails.check`, `guardrails.scope_check`, dan semua fungsi `analytics.*`; ekstraksi pesanan tetap memakai `p.message`. Tambah ke `SLANG`: `hri→hari`, `yg→yang`, `aj→aja`, `sm→sama` bila belum ada.
- [ ] **Step 5: Jalankan** — `pytest tests/test_fuzzy.py tests/test_admin_scenarios.py -q`. Expected: `test_fuzzy` hijau; kelompok B, C, D, E hijau. A8 dan F2 mungkin masih merah (Task 3).
- [ ] **Step 6: Regresi** — `pytest -q` (16 lama tetap hijau) dan `python tests/run_evaluation.py --no-llm` (tetap ≥ 29/30).

---

### Task 3: Aturan kehadiran tidak boleh menolak pesanan + perbaiki pesan penolakan (Review Focus 4)

**Files:**
- Modify: `app/guardrails.py` (`scope_check`, teks aturan kehadiran), `app/chat.py` (pemanggilan `scope_check`)

**Interfaces:**
- Consumes: `correct_keywords` (Task 2).
- Produces: `scope_check(text: str, is_order: bool = False) -> str | None` — bila `is_order` benar, aturan kehadiran dan shift dilewati; aturan aksi tulis dan lainnya tetap berlaku.

- [ ] **Step 1: Test merah** — jalankan `pytest tests/test_admin_scenarios.py -q -k "A8 or F1 or F2 or E1"`. Expected: A8 gagal (ditolak sebagai kehadiran), E1 gagal pada `not_contains "dilayani kasir"`.
- [ ] **Step 2: Implement** — di `handle_chat`, `is_order` bernilai benar bila intent `pesan_menu` **dan** parser menemukan ≥ 1 item menu. Hanya dua aturan (kehadiran, shift) yang dikecualikan; `"ubah harga matcha jadi 15 ribu"` tetap ditolak (uji yang sudah ada `test_api.py` dan e2e menjaga ini).
- [ ] **Step 3: Ubah teks aturan kehadiran** — hapus saran "berapa transaksi yang dilayani kasir"; ganti dengan saran yang benar-benar ada: "coba tanya \"berapa transaksi hari ini?\"" (Pemilik) tanpa menyebut per kasir.
- [ ] **Step 4: Jalankan semua** — `pytest -q`. Expected: 16 lama + `test_fuzzy` (4) + 30 skenario = 50 lulus.

---

### Task 4: Evaluasi akhir dan dokumen

**Files:**
- Modify: `docs/PRD-Koffie-Kawan.md`, `README.md`
- Create: `reports/scenarios_admin_final.md`

- [ ] **Step 1: Cek tidak ada penurunan intent** — jalankan classifier pada `data/intents_handwritten_test.csv` dengan teks yang sudah lewat `correct_keywords`; akurasi harus ≥ 0,917 (angka README bagian 5.5). Bila turun, kosakata terlalu agresif: kecilkan `DOMAIN_VOCAB`, bukan melonggarkan batas.
- [ ] **Step 2: Tulis `reports/scenarios_admin_final.md`** — tabel 30 skenario (ID, teks, hasil) dari hasil `pytest -q -rA`, ditambah perbandingan dengan `scenarios_admin_baseline.md`. Jangan ubah angka lulus secara manual.
- [ ] **Step 3: Perbarui PRD** — tambah bagian 6.4 "Penggunaan AI per peran" (tabel Keputusan Produk di atas), keputusan **D8: kehadiran karyawan tidak dibuat; ditolak jujur**, dan pertanyaan terbuka "dua akun Pemilik (owner + penanggung jawab)?" di bagian 17.
- [ ] **Step 4: Perbarui README** — tambah baris di bagian 7 untuk "30 skenario admin/kasir + typo" dengan hasil dari Step 2, dan catat keterbatasannya: koreksi typo hanya untuk kosakata domain, bukan koreksi ejaan umum.
- [ ] **Step 5: Jalankan** `pytest -q` dan `python tests/run_evaluation.py --no-llm`. Expected: 50 lulus; evaluasi ≥ 29/30.

---

## Pemeriksaan Mandiri

- **Cakupan:** pertanyaan "AI untuk apa per peran" → bagian Keputusan Produk + Task 4 Step 3; kehadiran → keputusan + Task 3; skenario → tabel + Task 1; tahan typo → Task 2; Review Focus 1–5 masing-masing punya skenario (1: E1–E6; 2: C1–C7; 3: D1–D3; 4: A8, F1, F2; 5: A3–A5, B2, B4, C3, C5, E6).
- **Konsistensi nama:** `correct_keywords`, `DOMAIN_VOCAB`, `scope_check(text, is_order)`, `CTX`, `handle_chat` dipakai konsisten.
- **Proporsi:** kode hanya berupa runner test dan 4 test unit; sisanya keputusan dan data skenario.
- **Risiko yang diakui:** skenario di-tulis bersamaan dengan perbaikan, jadi 30/30 bisa terlalu optimistis (seperti `scenarios_30.json` di README 7.5). Setelah hijau, tulis 10 kalimat typo baru yang dikunci dulu sebelum dijalankan, lalu laporkan hasil jujurnya di `scenarios_admin_final.md`.
