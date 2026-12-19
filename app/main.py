"""Koffie Kawan AI Service (FastAPI).

Dipanggil oleh backend Go (internal/service/ai_service.go):
  POST /internal/v1/inference   header X-Internal-Service-Key
Dokumentasi interaktif: /docs (Swagger UI), /openapi.json
"""
from __future__ import annotations

import hmac
import logging
import sys
import time
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.catalog import default_menus
from app.chat import handle_chat
from app.config import get_settings
from app.extraction.order import extract_order
from app.intent.classifier import classify, model_info
from app.schemas import ChatPayload, ClassifyPayload, ExtractOrderPayload, InferenceRequest, InferenceResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("ai.api")

app = FastAPI(
    title="Koffie Kawan AI Service",
    version="1.0.0",
    description="Layanan AI internal untuk aplikasi kasir Koffie Kawan: klasifikasi intent, ekstraksi pesanan "
                "(Gemini + fallback rule), RAG menu/resep/HPP, dan jawaban penjualan/stok. Hanya membaca data "
                "yang dikirim backend (read-only), tidak pernah menulis ke database.",
)


def verify_key(x_internal_service_key: str | None = Header(default=None)) -> None:
    expected = get_settings().internal_service_key
    if not expected:
        return  # mode development lokal tanpa key
    if not x_internal_service_key or not hmac.compare_digest(x_internal_service_key, expected):
        raise HTTPException(status_code=401, detail="X-Internal-Service-Key tidak valid")


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"success": False, "error": str(exc.detail)})


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    msg = "; ".join(f"{'.'.join(map(str, e['loc'][1:]))}: {e['msg']}" for e in exc.errors())
    return JSONResponse(status_code=400, content={"success": False, "error": f"Payload tidak valid - {msg}"})


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.exception("error tak terduga")
    return JSONResponse(status_code=500, content={"success": False, "error": "Terjadi kesalahan di layanan AI."})


@app.on_event("startup")
def warmup() -> None:
    model_info()  # muat model intent sekali di awal
    if get_settings().llm_enabled:
        from app.rag.retriever import get_retriever

        get_retriever().ensure_index()


@app.get("/health", tags=["system"])
def health():
    s = get_settings()
    from app.rag.retriever import get_retriever

    return {"status": "ok", "intent_model": model_info(), "llm_enabled": s.llm_enabled,
            "llm_model": s.gemini_model if s.llm_enabled else None,
            "rag_backend": "chromadb" if get_retriever().vector_ready else "tfidf-fallback"}


@app.post("/internal/v1/inference", response_model=InferenceResponse, tags=["inference"],
          dependencies=[Depends(verify_key)],
          responses={400: {"model": InferenceResponse, "description": "Payload tidak valid"},
                     401: {"model": InferenceResponse, "description": "Service key salah"}})
def inference(req: InferenceRequest) -> InferenceResponse:
    t0 = time.perf_counter()
    try:
        if req.task == "chat":
            result = handle_chat(ChatPayload(**req.payload))
        elif req.task == "extract_order":
            p = ExtractOrderPayload(**req.payload)
            menus = [m.model_dump() for m in p.menus] if p.menus else default_menus()
            draft, fb, err = extract_order(p.text, menus, use_llm=get_settings().llm_enabled)
            result = {**draft, "fallback_used": fb, "llm_error": err}
        elif req.task == "stock_prediction":
            analytics_parent = str(Path(__file__).resolve().parents[2])
            if analytics_parent not in sys.path:
                sys.path.insert(0, analytics_parent)
            from analytics.stock_predictor import compute_stock_prediction

            result = compute_stock_prediction(
                transactions=req.payload.get("transactions"),
                recipes=req.payload.get("recipes"),
                ingredients=req.payload.get("ingredients"),
            )
        else:
            p = ClassifyPayload(**req.payload)
            result = classify(p.text)
    except ValidationError as exc:
        msg = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        raise HTTPException(status_code=400, detail=f"Payload tidak valid - {msg}") from exc
    result["latency_ms"] = round((time.perf_counter() - t0) * 1000)
    log.info("task=%s intent=%s fallback=%s %sms", req.task, result.get("intent"), result.get("fallback_used"),
             result["latency_ms"])
    return InferenceResponse(success=True, result=result)
