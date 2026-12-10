# Evaluasi retrieval RAG

15 pertanyaan berlabel (`tests/rag_questions.json`), top-k = 4.

| Backend | hit@k (file benar) | MRR | isi@k (kata kunci ada) |
|---|---|---|---|
| chromadb (Gemini embedding) | 15/15 | 0.956 | 15/15 |
| tfidf (fallback) | 10/15 | 0.633 | 14/15 |

| Pertanyaan | Sumber benar | Peringkat (vektor) | Peringkat (TF-IDF) |
|---|---|---|---|
| menu non kopi apa aja? | menu.md | 1 | 1 |
| minuman yang ada yakultnya apa saja? | menu.md | 1 | - |
| add-on apa saja yang tersedia? | menu.md | 1 | 1 |
| bahan apa saja yang dipakai untuk kopi susu pisang? | resep_hpp.md | 1 | - |
| resep choco pandan pakai apa? | resep_hpp.md | 1 | 1 |
| berapa gram bubuk matcha per gelas? | resep_hpp.md | 1 | 2 |
| menu dengan margin paling besar apa? | resep_hpp.md | 3 | - |
| susu kental manis dibeli per apa? | bahan.md | 1 | 1 |
| harga beli biji kopi berapa? | bahan.md | 1 | - |
| kedai buka hari apa saja? | profil_usaha.md | 1 | 1 |
| metode pembayaran apa yang diterima? | profil_usaha.md | 1 | 1 |
| siapa target pelanggan koffie kawan? | profil_usaha.md | 1 | 1 |
| apakah koffie kawan jual minuman beralkohol? | profil_usaha.md | 1 | 1 |
| bagaimana alur pesanan dari chatbot sampai bayar? | profil_usaha.md | 1 | 1 |
| kopi apa yang rasanya paling kuat? | menu.md | 1 | - |
