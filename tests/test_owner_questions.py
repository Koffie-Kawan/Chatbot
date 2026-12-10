"""Pertanyaan Pemilik dengan kata sehari-hari (pemasukan, cuan, laku, ...). Tanpa LLM.

Tidak boleh berakhir "kurang paham" bila maksudnya jelas, dan pertanyaan di luar konteks tetap ditolak.
"""
import pytest

from app.config import get_settings
from app.schemas import ChatPayload

CTX = {"role": "pemilik", "now": "2026-10-30T10:00:00+07:00",
       "stock": [{"nama": "Susu UHT", "stok": 4, "min": 5, "satuan": "Kotak"},
                 {"nama": "Biji Kopi", "stok": 900, "min": 500, "satuan": "gram"}]}

CASES = [
    ("hari ini pemasukkannya berapa", "tanya_penjualan"),
    ("pendapatan hari ini berapa", "tanya_penjualan"),
    ("hari ini dapet berapa", "tanya_penjualan"),
    ("uang masuk hari ini berapa", "tanya_penjualan"),
    ("cuan hari ini berapa", "tanya_penjualan"),
    ("omzet minggu ini", "tanya_penjualan"),
    ("total penjualan bulan ini", "tanya_penjualan"),
    ("bulan lalu omzetnya berapa", "tanya_penjualan"),
    ("rata rata sehari dapet berapa", "tanya_penjualan"),
    ("berapa transaksi hari ini", "tanya_penjualan"),
    ("udah laku berapa gelas hari ini", "tanya_penjualan"),
    ("menu paling laku apa", "tanya_penjualan"),
    ("yang paling banyak dibeli minggu ini apa", "tanya_penjualan"),
    ("kopi apa yang paling laris bulan ini", "tanya_penjualan"),
    ("lebih banyak qris atau tunai", "tanya_penjualan"),
    ("modal segelas kopi susu jawa berapa", "tanya_menu_resep"),
    ("untung per gelas matcha berapa", "tanya_menu_resep"),
    ("menu yang paling untung apa", "tanya_menu_resep"),
    ("hpp americano", "tanya_menu_resep"),
    ("resep kopi susu jawa", "tanya_menu_resep"),
    ("harga matcha berapa", "tanya_menu_resep"),
    ("stok apa aja yang mau habis", "tanya_stok"),
    ("perlu belanja apa hari ini", "tanya_stok"),
    ("biji kopi tinggal berapa", "tanya_stok"),
    ("susu uht cukup buat berapa gelas kopi susu jawa", "tanya_stok"),
    ("untung bersih bulan ini berapa", "di_luar_kemampuan"),
    ("siapa yang masuk hari ini", "di_luar_kemampuan"),
    ("gaji karyawan bulan ini", "di_luar_kemampuan"),
]


@pytest.fixture()
def chat(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    from app.chat import handle_chat

    yield lambda msg, role="pemilik": handle_chat(ChatPayload(message=msg, context={**CTX, "role": role}))
    get_settings.cache_clear()


@pytest.mark.parametrize("msg,intent", CASES, ids=[c[0] for c in CASES])
def test_owner_question(chat, msg, intent):
    r = chat(msg)
    assert r["intent"] == intent and "kurang paham" not in r["reply"]


def test_kasir_still_blocked_from_income(chat):
    assert "pemilik" in chat("cuan hari ini berapa", role="kasir")["reply"].lower()
