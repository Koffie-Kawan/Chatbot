"""Regresi dari review akhir branch (pesanan yang tidak boleh ditolak, kata biasa yang tidak boleh dikoreksi)."""
import pytest

from app.config import get_settings
from app.fuzzy import correct_keywords
from app.schemas import ChatPayload


@pytest.fixture()
def chat(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    from app.chat import handle_chat

    yield lambda msg: handle_chat(ChatPayload(message=msg, context={"role": "kasir"}))
    get_settings.cache_clear()


def test_ambiguous_order_mentioning_hadir_is_order(chat):
    r = chat("5 kopsu buat peserta yang hadir rapat")
    assert r["intent"] == "pesan_menu" and r["order_draft"]["ambiguous"]


def test_customer_name_not_corrected():
    assert correct_keywords("kopi susu 2 an hadi") == "kopi susu 2 an hadi"
    assert correct_keywords("pesanan atas nama jaya") == "pesanan atas nama jaya"


def test_common_words_not_corrected():
    for w in ["bukan", "warga", "model", "garis", "lari", "kemari", "reset", "stik"]:
        assert correct_keywords(w) == w


def test_order_with_name_hadi_is_order(chat):
    r = chat("kopi susu 2 an hadi")
    assert r["intent"] == "pesan_menu"


def test_repeated_letters_in_order(chat):
    d = chat("2 kopsuuu jawaaa")["order_draft"]
    assert {i["menuId"]: i["qty"] for i in d["items"]} == {"m2": 2}
