"""Ekstraksi pesanan: Gemini (JSON terstruktur) dengan validasi ketat + fallback rule parser.

Prinsip keamanan data:
- menuId/nama/harga SELALU diambil dari daftar menu (payload backend), bukan dari teks LLM.
- Hasil hanya DRAFT (needs_confirmation=true). Penyimpanan pesanan dilakukan backend setelah kasir konfirmasi.
"""
from __future__ import annotations

import logging

from app.extraction.rule_parser import parse_order
from app.llm import gemini, prompts
from app.preprocess import normalize

log = logging.getLogger("ai.order")


def _validate_llm_output(raw: dict, menus: list[dict]) -> dict:
    by_id = {m["id"]: m for m in menus if m.get("aktif", True)}
    items: list[dict] = []
    unknown = [str(u) for u in raw.get("unknown", []) if str(u).strip()]
    for it in raw.get("items", []):
        m = by_id.get(str(it.get("menu_id")))
        if not m:  # LLM menyebut id yang tidak ada / nonaktif -> jangan dipercaya
            unknown.append(str(it.get("menu_id")))
            continue
        qty = max(1, min(int(it.get("qty") or 1), 50))
        existing = next((x for x in items if x["menuId"] == m["id"]), None)
        if existing:
            existing["qty"] += qty
        else:
            items.append({"menuId": m["id"], "name": m["nama"], "price": int(m["harga"]), "qty": qty,
                          "note": str(it.get("note") or "").strip()})
    ambiguous = []
    for a in raw.get("ambiguous", []):
        opts = [by_id[o] for o in a.get("options", []) if o in by_id]
        # Teks yang persis sama dengan nama satu menu ("yakult" -> Yakult) tidak ambigu, walau
        # ada menu lain yang memuat kata itu (Mango Yakult, dst.). Diputuskan di sini, bukan oleh LLM.
        exact = [o for o in opts if normalize(o["nama"]) == normalize(str(a.get("text", "")))]
        if len(exact) == 1:
            opts = exact
        if len(opts) >= 2:
            ambiguous.append({"text": a.get("text", ""), "qty": max(1, int(a.get("qty") or 1)),
                              "options": [{"menuId": o["id"], "name": o["nama"], "price": int(o["harga"])} for o in opts]})
        elif len(opts) == 1:
            qty = max(1, int(a.get("qty") or 1))
            existing = next((x for x in items if x["menuId"] == opts[0]["id"]), None)
            if existing:
                existing["qty"] += qty
            else:
                items.append({"menuId": opts[0]["id"], "name": opts[0]["nama"], "price": int(opts[0]["harga"]),
                              "qty": qty, "note": ""})
    return {"items": items, "ambiguous": ambiguous, "unknown": unknown,
            "customer": str(raw.get("customer") or "").strip().title()}


def extract_order(text: str, menus: list[dict], use_llm: bool = True) -> tuple[dict, bool, str | None]:
    """Return (draft, fallback_used, llm_error_code)."""
    active = [m for m in menus if m.get("aktif", True)]
    llm_error = None
    if use_llm:
        try:
            raw = gemini.generate_json(prompts.order_prompt(text, active), prompts.ORDER_SYSTEM, prompts.ORDER_SCHEMA)
            draft = _validate_llm_output(raw, active)
            return _finish(draft), False, None
        except gemini.LLMError as exc:
            llm_error = exc.code
            log.info("ekstraksi LLM gagal (%s), pakai rule parser", exc.code)
    return _finish(parse_order(text, active)), True, llm_error


def _finish(draft: dict) -> dict:
    draft["total"] = sum(i["price"] * i["qty"] for i in draft["items"])
    draft["needs_confirmation"] = True
    # Tidak ada item jelas sama sekali -> alihkan ke input manual (indikator Project Plan)
    draft["needs_manual_input"] = not draft["items"] and not draft["ambiguous"]
    return draft


def draft_reply(draft: dict, fallback_used: bool) -> str:
    lines = []
    if draft["items"]:
        lines.append("Draft pesanan" + (f" atas nama {draft['customer']}" if draft.get("customer") else "") + ":")
        for i in draft["items"]:
            note = f" ({i['note']})" if i.get("note") else ""
            lines.append(f"- {i['qty']}x {i['name']}{note} = {_rp(i['price'] * i['qty'])}")
        lines.append(f"Total: {_rp(draft['total'])}")
    for a in draft["ambiguous"]:
        lines.append(f"'{a['text']}' maksudnya yang mana? " + " / ".join(o["name"] for o in a["options"]))
    if draft["unknown"]:
        lines.append("Tidak ada di menu: " + ", ".join(draft["unknown"]) + ".")
    if draft["needs_manual_input"]:
        return ("Maaf, saya belum bisa membaca pesanan itu. Silakan input manual di halaman Kasir, "
                "atau ketik ulang dengan nama menu yang jelas (contoh: 2 Kopi Susu Jawa).")
    lines.append("Cek dulu ya, lalu tekan Konfirmasi untuk menyimpan pesanan.")
    if fallback_used:
        lines.append("(Asisten AI sedang sibuk, pesanan dibaca dengan mode sederhana. Mohon dicek ulang.)")
    return "\n".join(lines)


def _rp(n: int) -> str:
    return "Rp" + f"{n:,}".replace(",", ".")
