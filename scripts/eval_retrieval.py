"""Evaluasi retrieval RAG: ChromaDB + Gemini embedding vs TF-IDF fallback.

Metrik:
- hit@k  : apakah ada chunk dari file sumber yang benar di top-k
- MRR    : 1/peringkat chunk benar pertama (0 jika tidak ada)
- isi@k  : apakah kata kunci wajib muncul di salah satu chunk top-k (cek isi, bukan cuma nama file)

Jalankan: python scripts/eval_retrieval.py   -> reports/retrieval_eval.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.rag.retriever import Retriever  # noqa: E402


def evaluate(r: Retriever, questions: list[dict], k: int, force_tfidf: bool) -> tuple[dict, list[dict]]:
    if force_tfidf:
        r.ensure_index = lambda: False  # paksa jalur fallback TF-IDF
    rows, hits, mrr, content = [], 0, 0.0, 0
    for item in questions:
        res, backend = r.search(item["q"], k=k)
        srcs = [c.get("source", "") for c in res]
        rank = next((i + 1 for i, s in enumerate(srcs) if s == item["source"]), 0)
        has = any(item["must"] in c.get("text", "").lower() for c in res)
        hits += rank > 0
        mrr += 1 / rank if rank else 0
        content += has
        rows.append({"q": item["q"], "expect": item["source"], "got": srcs, "rank": rank, "content": has, "backend": backend})
    n = len(questions)
    return {"hit@k": f"{hits}/{n}", "mrr": round(mrr / n, 3), "isi@k": f"{content}/{n}", "backend": rows[0]["backend"]}, rows


def main() -> None:
    k = get_settings().rag_top_k
    qs = json.loads((ROOT / "tests" / "rag_questions.json").read_text(encoding="utf-8"))
    r = Retriever()
    vec, vec_rows = evaluate(r, qs, k, force_tfidf=False)
    tf, tf_rows = evaluate(Retriever(), qs, k, force_tfidf=True)
    md = [
        "# Evaluasi retrieval RAG",
        "",
        f"{len(qs)} pertanyaan berlabel (`tests/rag_questions.json`), top-k = {k}.",
        "",
        "| Backend | hit@k (file benar) | MRR | isi@k (kata kunci ada) |",
        "|---|---|---|---|",
        f"| {vec['backend']} (Gemini embedding) | {vec['hit@k']} | {vec['mrr']} | {vec['isi@k']} |",
        f"| tfidf (fallback) | {tf['hit@k']} | {tf['mrr']} | {tf['isi@k']} |",
        "",
        "| Pertanyaan | Sumber benar | Peringkat (vektor) | Peringkat (TF-IDF) |",
        "|---|---|---|---|",
        *[f"| {a['q']} | {a['expect']} | {a['rank'] or '-'} | {b['rank'] or '-'} |" for a, b in zip(vec_rows, tf_rows)],
    ]
    (ROOT / "reports" / "retrieval_eval.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"vector": vec, "tfidf": tf}, indent=2))
    for a in vec_rows:
        if not a["rank"] or not a["content"]:
            print("MISS vektor:", a["q"], a["got"], "isi" if a["content"] else "tanpa-isi")


if __name__ == "__main__":
    main()
