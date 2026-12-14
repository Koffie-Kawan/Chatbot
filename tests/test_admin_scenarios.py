"""30 skenario Kasir/Pemilik dengan salah ketik (plan 2026-12-10-skenario-admin-kasir-tahan-typo).

Dijalankan tanpa LLM supaya deterministik. Data skenario: tests/scenarios_admin.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.config import get_settings
from app.schemas import ChatPayload

SCENARIOS = json.loads((Path(__file__).parent / "scenarios_admin.json").read_text(encoding="utf-8"))
CTX = {
    "now": "2026-10-30T10:00:00+07:00",  # Jumat, dalam periode data dummy Jan-Okt 2026
    "stock": [{"nama": "Susu UHT", "stok": 4, "min": 5, "satuan": "Kotak"},
              {"nama": "Biji Kopi", "stok": 900, "min": 500, "satuan": "gram"}],
}


@pytest.fixture()
def nollm(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.parametrize("sc", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_scenario(sc, nollm):
    from app.chat import handle_chat

    res = handle_chat(ChatPayload(message=sc["text"], context={**CTX, "role": sc["role"]}))
    e = sc["expect"]
    reply = res["reply"].lower()
    if "intent" in e:
        assert res["intent"] == e["intent"]
    if "items" in e:
        assert {i["menuId"]: i["qty"] for i in res["order_draft"]["items"]} == e["items"]
    if "customer" in e:
        assert res["order_draft"]["customer"].lower() == e["customer"].lower()
    if e.get("unknown"):
        assert res["order_draft"]["unknown"]
    for s in e.get("contains", []):
        assert s.lower() in reply
    for s in e.get("not_contains", []):
        assert s.lower() not in reply
