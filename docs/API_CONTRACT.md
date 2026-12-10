# Kontrak API AI Service ↔ Backend Go ↔ Frontend

Untuk: Nibras (Backend), Clara (Frontend), Tahta (AI). Spesifikasi lengkap dan bisa dicoba: `GET /docs` (Swagger) / [`openapi.json`](openapi.json).

## 1. Alur

```
FE Chat (login Kasir/Pemilik)
  └─ POST /api/v1/ai/chat            (Backend Go, JWT)         ← endpoint BARU yang diusulkan
       ├─ backend menyusun context dari DB (read-only): menu, stok, ringkasan/pesanan lunas, role dari JWT
       ├─ POST {AI_SERVICE_URL}/internal/v1/inference   header X-Internal-Service-Key
       ├─ simpan riwayat ke tabel ai_chat_logs
       └─ balikan result ke FE
FE menampilkan reply; jika ada order_draft → tombol [Konfirmasi] [Ubah]
  └─ Konfirmasi → POST /api/v1/orders (endpoint yang SUDAH ADA, source:"Chatbot", raw_text: pesan asli)
```

**Dua jalur diterima, backend yang memilih:** `/api/v1/ai/inference` (FE menyusun `context`, **jalur yang dipakai FE sekarang**) dan `/api/v1/ai/chat` di atas (backend menyusun `context` dari DB, diusulkan). AI service tidak berubah untuk keduanya.

AI service **tidak pernah menulis ke database**. Pesanan baru tersimpan setelah kasir menekan Konfirmasi, dan stok baru terpotong saat pembayaran (`POST /orders/:id/pay`). Dengan begitu pesanan iseng tidak memotong stok.

## 2. Endpoint AI service

`POST /internal/v1/inference` sudah cocok dengan client Go `internal/service/ai_service.go` tanpa perubahan.

Header: `Content-Type: application/json`, `X-Internal-Service-Key: <AI_SERVICE_API_KEY>`

### task `chat` (dipakai FE)
```json
{
  "task": "chat",
  "payload": {
    "message": "2 kopsu jawa 1 amer an. Budi",
    "session_id": "uuid-sesi-chat",
    "context": {
      "role": "kasir",
      "now": "2026-12-08T09:15:00+07:00",
      "menus": [{"id": "m2", "nama": "Kopi Susu Jawa", "harga": 21000, "kategori": "Kopi", "aktif": true}],
      "stock": [{"nama": "Susu UHT", "stok": 4, "min": 5, "satuan": "Kotak"}],
      "orders": [{"createdAt": "2026-12-08T08:01:00+07:00", "paidAt": "2026-12-08T08:02:00+07:00", "paid": true,
                  "paymentMethod": "QRIS", "total": 42000, "source": "Kasir",
                  "items": [{"name": "Kopi Susu Jawa", "qty": 2}]}]
    }
  }
}
```

| Field context | Wajib? | Keterangan |
|---|---|---|
| `role` | ya | `kasir` / `pemilik`. **Ambil dari klaim JWT di backend, jangan dari body FE.** Data penjualan hanya dijawab untuk `pemilik`. |
| `menus` | disarankan | Menu dari tabel `menus`. Kosong → AI pakai katalog Excel (harga bisa beda dari DB). |
| `stock` | untuk tanya stok | Dari tabel `bahan` (`nama, stok, min, satuan`). |
| `orders` **atau** `summary` | untuk tanya penjualan | `orders`: pesanan lunas ±62 hari terakhir (AI yang mengagregasi). Atau `summary` jika backend mau menghitung sendiri. Kosong → AI memakai data contoh Excel dan menandainya. |
| `now` | opsional | Waktu server, supaya "hari ini/bulan ini" konsisten dengan DB. |

Response `200`:
```json
{
  "success": true,
  "result": {
    "intent": "pesan_menu",
    "confidence": 0.78,
    "reply": "Draft pesanan atas nama Budi:\n- 2x Kopi Susu Jawa = Rp42.000\n- 1x Americano = Rp21.000\nTotal: Rp63.000\nCek dulu ya, lalu tekan Konfirmasi untuk menyimpan pesanan.",
    "order_draft": {
      "items": [{"menuId": "m2", "name": "Kopi Susu Jawa", "price": 21000, "qty": 2, "note": ""},
                {"menuId": "m16", "name": "Americano", "price": 21000, "qty": 1, "note": ""}],
      "ambiguous": [{"text": "kopi susu", "qty": 3, "options": [{"menuId": "m1", "name": "Kopi Susu Kawan", "price": 21000}]}],
      "unknown": ["nasi goreng"],
      "customer": "Budi",
      "total": 63000,
      "needs_confirmation": true,
      "needs_manual_input": false
    },
    "sources": [],
    "needs_manual_input": false,
    "fallback_used": false,
    "latency_ms": 840
  },
  "error": null
}
```

| Field result | Arti untuk FE |
|---|---|
| `intent` | `pesan_menu`, `tanya_menu_resep`, `tanya_penjualan`, `tanya_stok`, `sapaan`, `di_luar_konteks`, `di_luar_kemampuan` (terkait usaha tapi datanya tidak ada di sistem, mis. kehadiran/gaji: tampilkan `reply` apa adanya, tanpa tombol Konfirmasi) |
| `reply` | Teks yang ditampilkan di bubble chat (selalu ada) |
| `order_draft` | Hanya untuk `pesan_menu`. Bentuknya sama dengan `parseOrder()` di `src/utils/chatParser.js` + `customer`, `total`, `note` |
| `order_draft.ambiguous` | Tampilkan chip pilihan menu; setelah dipilih masukkan ke items dengan `qty` |
| `needs_manual_input` | `true` → tampilkan tombol "Input manual di Kasir" |
| `fallback_used` | `true` → Gemini tidak tersedia/kuota habis, hasil dari mode sederhana (boleh tampilkan badge "mode sederhana") |
| `sources` | Sumber dokumen RAG (opsional ditampilkan) |

### task `extract_order` / `classify_intent`
Untuk pengujian & integrasi lain. `extract_order` payload `{text, menus?}` → `order_draft`. `classify_intent` payload `{text}` → `{intent, confidence, probs}`.

## 3. Kode error

| HTTP | `error` | Penanganan backend |
|---|---|---|
| 400 | `Payload tidak valid - ...` | Bug di penyusunan payload → log, balas FE 400 |
| 401 | `X-Internal-Service-Key tidak valid` | Cek env `AI_SERVICE_API_KEY` = `INTERNAL_SERVICE_KEY` |
| 500 | `Terjadi kesalahan di layanan AI.` | Balas FE: "Asisten sedang bermasalah, silakan input manual." |
| timeout / 502 | (tidak ada body) | Sama seperti 500. `AI_SERVICE_TIMEOUT=30s` sudah cukup (AI memotong tiap panggilan Gemini di 7 detik, maksimal 2 percobaan, lalu fallback). |

Kuota/timeout Gemini **tidak** menjadi error: AI tetap membalas `200` dengan `fallback_used: true`.

Catatan: `ai_handler.go` saat ini membalas 500 untuk semua status 4xx dari AI. Disarankan meneruskan `aiResp.Error` ke FE agar pesannya jelas.

## 4. Permintaan ke Backend (Nibras)

1. **Endpoint `POST /api/v1/ai/chat`** (JWT, kasir & pemilik) body `{message, session_id}` → susun `context` dari DB (menu aktif, `bahan`, pesanan lunas 62 hari terakhir), isi `role` dari JWT, panggil `RunInference(task:"chat")`.
2. **Tabel riwayat** (checklist: riwayat Gen AI tersimpan di DB):
   ```sql
   CREATE TABLE IF NOT EXISTS ai_chat_logs (
       id BIGSERIAL PRIMARY KEY,
       session_id VARCHAR(64) NOT NULL,
       user_id UUID,
       role VARCHAR(16) NOT NULL,
       message TEXT NOT NULL,
       intent VARCHAR(32),
       confidence REAL,
       reply TEXT,
       order_draft JSONB,
       fallback_used BOOLEAN NOT NULL DEFAULT FALSE,
       latency_ms INTEGER,
       confirmed_order_id VARCHAR(64) REFERENCES orders(id),
       created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
   );
   CREATE INDEX IF NOT EXISTS idx_ai_chat_logs_session ON ai_chat_logs (session_id, created_at);
   ```
3. **Env produksi:** `AI_SERVICE_URL=https://<space>.hf.space`, `AI_SERVICE_API_KEY=<sama dengan secret di HF>`.
4. **Data seed bahan:** `koffie_seed.go` punya 6 bahan dengan kode berbeda dari Excel (mis. `BHN-001` = "Sirup" vs "Biji Kopi" di Excel). Hitungan "cukup untuk berapa gelas" mencocokkan **nama** bahan dengan sheet Data Resep, jadi sebaiknya seed bahan disamakan dengan 21 bahan Excel.

## 5. Permintaan ke Frontend (Clara)

1. `src/pages/Chatbot.jsx`: ganti `answerQuestion()` lokal dengan panggilan `POST /api/v1/ai/chat` lewat `src/services/api.js`; tampilkan indikator "mengetik" selama request, dan pesan error jika gagal.
2. Bila `order_draft` ada: render kartu draft (item, qty, total, customer), chip pilihan untuk `ambiguous`, daftar `unknown`, lalu tombol **Konfirmasi** → `createOrder({source:'Chatbot', customer, items})` yang sudah ada, dan **Ubah** → buka halaman Kasir dengan item terisi.
3. Halaman chat dibuka untuk Kasir juga (input pesanan cepat); pertanyaan omzet tetap dibatasi backend/AI untuk Pemilik.
