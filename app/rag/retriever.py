"""RAG: knowledge/*.md -> chunk per bagian "## " -> embedding Gemini -> ChromaDB -> top-k -> Gemini.

Komponen (sesuai checklist): generation = Gemini, embedding = gemini-embedding-001, vector DB = ChromaDB.
Fallback offline: jika embedding/LLM tidak tersedia, retrieval memakai TF-IDF (scikit-learn) dan
jawaban berupa kutipan langsung potongan dokumen teratas, sehingga fitur tetap berfungsi.
"""
from __future__ import annotations

import hashlib
import logging
import re
import threading

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import get_settings
from app.llm import gemini, prompts
from app.preprocess import normalize

log = logging.getLogger("ai.rag")
COLLECTION = "koffie_kawan_kb"


def load_chunks() -> list[dict]:
    chunks = []
    for path in sorted(get_settings().knowledge_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        for part in re.split(r"\n(?=## )", text):
            part = part.strip()
            if not part.startswith("## "):
                continue  # judul dokumen (# ...) digabung ke bagian, bukan chunk tersendiri
            title, _, body = part.partition("\n")
            chunks.append({"id": f"{path.stem}:{len(chunks)}", "source": path.name,
                           "title": title[3:].strip(), "text": f"{title[3:].strip()}. {body.strip()}"})
    return chunks


class Retriever:
    def __init__(self):
        self.chunks = load_chunks()
        self._lock = threading.Lock()
        self._collection = None
        self.vector_ready = False
        # TF-IDF selalu tersedia (fallback offline)
        self._tfidf = TfidfVectorizer(preprocessor=normalize, ngram_range=(1, 2), sublinear_tf=True)
        self._matrix = self._tfidf.fit_transform([c["text"] for c in self.chunks])

    # ---------------------------------------------------------- vector store
    def _fingerprint(self) -> str:
        h = hashlib.sha1()
        for c in self.chunks:
            h.update(c["text"].encode())
        h.update(get_settings().gemini_embedding_model.encode())
        return h.hexdigest()[:16]

    def ensure_index(self) -> bool:
        """Bangun/muat index ChromaDB. Re-embed hanya jika isi knowledge berubah."""
        if self.vector_ready:
            return True
        s = get_settings()
        if not s.llm_enabled:
            return False
        with self._lock:
            if self.vector_ready:
                return True
            try:
                import chromadb

                client = chromadb.PersistentClient(path=str(s.chroma_dir))
                name = f"{COLLECTION}_{self._fingerprint()}"
                col = client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})
                if col.count() != len(self.chunks):
                    embs = gemini.embed([c["text"] for c in self.chunks], "RETRIEVAL_DOCUMENT")
                    col.upsert(ids=[c["id"] for c in self.chunks], embeddings=embs,
                               documents=[c["text"] for c in self.chunks],
                               metadatas=[{"source": c["source"], "title": c["title"]} for c in self.chunks])
                self._collection = col
                self.vector_ready = True
                log.info("ChromaDB siap: %s (%d chunk)", name, col.count())
            except Exception as exc:  # noqa: BLE001
                log.warning("index vektor gagal, pakai TF-IDF: %s", exc)
        return self.vector_ready

    # ---------------------------------------------------------- retrieval
    def search(self, query: str, k: int | None = None) -> tuple[list[dict], str]:
        k = k or get_settings().rag_top_k
        if self.ensure_index():
            try:
                qv = gemini.embed([query], "RETRIEVAL_QUERY")
                res = self._collection.query(query_embeddings=qv, n_results=k)
                out = [{"text": d, "source": m["source"], "title": m["title"], "score": round(1 - dist, 3)}
                       for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]
                return out, "chromadb"
            except Exception as exc:  # noqa: BLE001
                log.warning("query vektor gagal, pakai TF-IDF: %s", exc)
        sims = cosine_similarity(self._tfidf.transform([query]), self._matrix)[0]
        idx = sims.argsort()[::-1][:k]
        return [{**self.chunks[i], "score": round(float(sims[i]), 3)} for i in idx if sims[i] > 0], "tfidf"

    def answer(self, question: str) -> dict:
        chunks, backend = self.search(question)
        sources = [{"source": c["source"], "title": c["title"], "score": c["score"]} for c in chunks]
        if not chunks:
            return {"reply": "Maaf, datanya belum ada di sistem.", "sources": [], "fallback_used": backend != "chromadb"}
        try:
            reply = gemini.generate_text(prompts.rag_prompt(question, chunks), prompts.RAG_SYSTEM, temperature=0.2)
            return {"reply": reply, "sources": sources, "fallback_used": backend != "chromadb", "retrieval": backend}
        except gemini.LLMError as exc:
            top = chunks[0]
            return {"reply": f"{top['text']}\n\n(Asisten AI sedang sibuk, ini kutipan langsung dari data menu.)",
                    "sources": sources[:1], "fallback_used": True, "retrieval": backend, "llm_error": exc.code}


_retriever: Retriever | None = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever
