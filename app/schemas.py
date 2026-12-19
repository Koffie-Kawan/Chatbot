"""Kontrak API AI-service <-> Backend Go (lihat docs/API_CONTRACT.md).

Envelope mengikuti model Go `internal/model/ai.go`:
  request  {task, payload}
  response {success, result, error}
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class MenuIn(BaseModel):
    id: str
    nama: str
    harga: int = Field(gt=0)
    kategori: str = ""
    aktif: bool = True


class StockIn(BaseModel):
    nama: str
    stok: float
    min: float = 0
    satuan: str = ""


class OrderItemIn(BaseModel):
    name: str
    qty: int = 1


class OrderIn(BaseModel):
    createdAt: str
    paidAt: str | None = None
    paid: bool = True
    paymentMethod: str | None = None
    total: int = 0
    source: str = "Kasir"
    items: list[OrderItemIn] = []


class ChatContext(BaseModel):
    role: Literal["pemilik", "kasir"] = "kasir"
    now: str | None = Field(None, description="ISO datetime server backend; default waktu AI-service")
    menus: list[MenuIn] | None = Field(None, description="Menu dari DB. Kosong -> pakai katalog Excel")
    stock: list[StockIn] | None = None
    summary: dict[str, Any] | None = Field(None, description="Ringkasan penjualan yang sudah dihitung backend")
    orders: list[OrderIn] | None = Field(None, description="Alternatif summary: pesanan lunas periode terkait")


class ChatPayload(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: str | None = None
    context: ChatContext = ChatContext()

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message tidak boleh kosong")
        return v.strip()


class ExtractOrderPayload(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    menus: list[MenuIn] | None = None


class ClassifyPayload(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class InferenceRequest(BaseModel):
    task: Literal["chat", "extract_order", "classify_intent", "stock_prediction"]
    payload: dict[str, Any]

    model_config = {"json_schema_extra": {"examples": [
        {"task": "chat", "payload": {"message": "2 kopsu jawa 1 amer an. Budi", "session_id": "s-1",
                                     "context": {"role": "kasir"}}},
        {"task": "chat", "payload": {"message": "stok apa yang menipis?", "context": {"role": "pemilik", "stock": [
            {"nama": "Susu UHT", "stok": 4, "min": 5, "satuan": "Kotak"}]}}},
    ]}}


class InferenceResponse(BaseModel):
    success: bool
    result: dict[str, Any] | None = None
    error: str | None = None
