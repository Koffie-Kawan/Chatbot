"""Nama pelanggan di awal/tengah kalimat tidak boleh ikut terbaca sebagai menu."""
import pytest

from app.chat import default_menus
from app.extraction.rule_parser import parse_order

MENUS = default_menus()


def items(r):
    return {i["name"]: i["qty"] for i in r["items"]}


@pytest.mark.parametrize("text,expected_items", [
    ("pesanan an. dafi, order kopsu jawa 5 dan matcha 1", {"Kopi Susu Jawa": 5, "Matcha": 1}),
    ("pesanan atas nama dafi, order kopsu jawa 5 dan matcha 1", {"Kopi Susu Jawa": 5, "Matcha": 1}),
    ("atas nama dafi order kopsu jawa 5", {"Kopi Susu Jawa": 5}),
    ("a/n dafi. 2 matcha", {"Matcha": 2}),
    ("atas nama dafi kopsu jawa 5", {"Kopi Susu Jawa": 5}),
])
def test_name_before_order(text, expected_items):
    r = parse_order(text, MENUS)
    assert r["customer"] == "Dafi"
    assert items(r) == expected_items
    assert r["unknown"] == []


def test_unknown_menu_still_reported_but_name_kept():
    r = parse_order("pesanan atas nama dafi, order kopsu jawa 5 dan milo 1", MENUS)
    assert r["customer"] == "Dafi"
    assert items(r) == {"Kopi Susu Jawa": 5}
    assert r["unknown"] == ["milo"]


@pytest.mark.parametrize("text,name", [
    ("2 kopsu jawa 1 amer an. Budi lt 3", "Budi"),
    ("2 matcha atas nama Pak Hendra", "Pak Hendra"),
    ("2 matcha a/n siti aminah", "Siti Aminah"),
])
def test_name_at_end_still_works(text, name):
    assert parse_order(text, MENUS)["customer"] == name
