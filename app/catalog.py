"""Akses katalog hasil data/build_knowledge.py (menu, resep, bahan dari Excel UMKM).

Runtime selalu MEMPRIORITASKAN data menu/stok yang dikirim backend di payload (data live di DB).
Katalog ini hanya dipakai sebagai default (mis. saat payload tidak membawa menu) dan sumber resep/HPP.
"""
from __future__ import annotations

import json
from functools import lru_cache

from app.config import get_settings


@lru_cache
def load_catalog() -> dict:
    return json.loads(get_settings().catalog_path.read_text(encoding="utf-8"))


def default_menus() -> list[dict]:
    return [{k: m[k] for k in ("id", "nama", "harga", "kategori", "aktif")} for m in load_catalog()["menus"]]


def recipe_by_menu_name() -> dict[str, dict]:
    return {m["nama"].lower(): m for m in load_catalog()["menus"]}


def bahan_info() -> dict[str, dict]:
    return {b["nama"].lower(): b for b in load_catalog()["bahan"]}
