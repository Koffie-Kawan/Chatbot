"""Koreksi typo kata kunci domain (app/fuzzy.py)."""
from app.fuzzy import correct_keywords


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
    assert correct_keywords("kopsu jawa 2", protect={"jawa"}) == "kopsu jawa 2"   # jawa ~ jaga (jarak 1)
