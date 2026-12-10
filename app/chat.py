"""Orkestrasi chat admin: guardrail -> klasifikasi intent -> routing ke handler per intent."""
from __future__ import annotations

import logging
import re
from datetime import date, datetime

from app import guardrails
from app.business import analytics
from app.catalog import bahan_info, default_menus
from app.config import get_settings
from app.extraction.order import draft_reply, extract_order
from app.extraction.rule_parser import parse_order
from app.fuzzy import correct_keywords
from app.intent.classifier import classify
from app.llm import gemini, prompts
from app.preprocess import normalize
from app.rag.retriever import get_retriever
from app.schemas import ChatPayload

log = logging.getLogger("ai.chat")

GREETING = ("Halo! Saya asisten internal Koffie Kawan. Saya bisa bantu:\n"
            "- Input pesanan cepat, contoh: \"2 kopsu jawa 1 amer an. Budi\"\n"
            "- Cek harga, resep, dan HPP menu\n"
            "- Omzet & menu terlaris (Pemilik)\n"
            "- Stok bahan yang menipis")
THANKS = "Sama-sama! Kalau ada pesanan atau mau cek data lagi, ketik saja."
OWNER_ONLY = "Maaf, data penjualan dan omzet hanya bisa dilihat oleh Pemilik."


def _today(ctx) -> date:
    if ctx.now:
        try:
            return datetime.fromisoformat(ctx.now.replace("Z", "+00:00")).date()
        except ValueError:
            pass
    return date.today()


# Kata kunci yang mengonfirmasi tebakan classifier yang kurang yakin (data latih kecil belum kenal
# "pemasukan", "cuan", "laku", ...). Hanya menguatkan intent yang SAMA dengan tebakan, tidak mengganti.
_INTENT_WORDS = {
    "tanya_penjualan": re.compile(r"\b(omzet|penjualan|pemasuk\w*|pendapatan|penghasilan|cuan|uang masuk|dapet|dapat|"
                                  r"laku|laris|terlaris|terjual|dibeli|transaksi|qris|tunai|transfer|rata rata)\b"),
    "tanya_menu_resep": re.compile(r"\b(hpp|modal|margin|resep|harga)\b"),
    "tanya_stok": re.compile(r"\b(stok|belanja|habis|menipis|restock)\b"),
}

_STOCK_WORDS = re.compile(r"\b(stok|tinggal|sisa|masih|habis|abis|cukup|menipis|kosong|ada gak|ada)\b")


def _mentions_stock(text: str, bahan_names: list[str]) -> bool:
    q = normalize(text)
    if not _STOCK_WORDS.search(q):
        return False
    return any(re.search(rf"\b{re.escape(normalize(n))}\b", q) for n in bahan_names if n)


def _only_menu_and_qty(text: str, menu_names: list[str]) -> bool:
    from app.preprocess import NUM_WORDS

    rest = f" {normalize(text)} "
    found = False
    for name in sorted({normalize(n) for n in menu_names}, key=len, reverse=True):
        if f" {name} " in rest:
            rest, found = rest.replace(f" {name} ", " "), True
    leftover = [t for t in rest.split() if not (t.isdigit() or t in NUM_WORDS or t in ("gelas", "cup", "dan", "sama"))]
    return found and not leftover


def _phrase(question: str, facts: str) -> tuple[str, bool]:
    """LLM merangkai fakta jadi kalimat; jika gagal, kembalikan fakta apa adanya (tetap benar)."""
    if not get_settings().llm_enabled:
        return facts, True
    try:
        return gemini.generate_text(prompts.business_prompt(question, facts), prompts.BUSINESS_SYSTEM), False
    except gemini.LLMError:
        return facts, True


def handle_chat(p: ChatPayload) -> dict:
    s = get_settings()
    ctx = p.context
    menus = [m.model_dump() for m in ctx.menus] if ctx.menus else default_menus()
    menu_names = [m["nama"] for m in menus]
    # typo kata kunci domain dikoreksi untuk routing & agregasi; ekstraksi pesanan tetap pakai teks asli
    msg = correct_keywords(p.message, protect={w for n in menu_names for w in normalize(n).split()})

    cls = classify(msg, menu_names + ["kopi susu", "yakult", "choco", "latte", "espresso"])
    intent, conf = cls["intent"], cls["confidence"]
    base = {"intent": intent, "confidence": conf, "order_draft": None, "sources": [],
            "needs_manual_input": False, "fallback_used": False}

    # Guardrail kata kunci (alkohol, data sensitif) - kecuali di dalam pesanan, karena item terlarang
    # cukup masuk daftar "unknown" draft pesanan.
    blocked = guardrails.check(msg)
    if blocked and intent != "pesan_menu":
        return {**base, "intent": "di_luar_konteks", "reply": blocked}

    # Masih terkait usaha tapi data/fiturnya tidak ada di sistem, atau aksi tulis (AI read-only)
    parsed = parse_order(p.message, menus)
    is_order = intent == "pesan_menu" and bool(parsed["items"] or parsed["ambiguous"])
    out_of_system = guardrails.scope_check(msg, is_order=is_order)
    if out_of_system:
        return {**base, "intent": "di_luar_kemampuan", "reply": out_of_system}

    # Harga beli bahan baku ("harga beli susu uht berapa?") -> fakta dari sheet Data Bahan Baku
    price = analytics.bahan_price_facts(msg)
    if price:
        reply, fb = _phrase(msg, price)
        return {**base, "intent": "tanya_menu_resep", "reply": reply, "fallback_used": fb,
                "sources": [{"source": "bahan.md", "title": "harga beli bahan"}]}

    # Peringkat margin/HPP antar menu ("menu dengan margin paling besar apa?") -> dihitung dari data
    ranking = analytics.margin_ranking_facts(msg, menus)
    if ranking:
        reply, fb = _phrase(msg, ranking)
        return {**base, "intent": "tanya_menu_resep", "reply": reply, "fallback_used": fb,
                "sources": [{"source": "resep_hpp.md", "title": "HPP & margin per menu"}]}

    # Tanya HPP/modal/margin untuk sesuatu yang bukan menu ("HPP croissant?") -> jawab jujur, bukan menolak umum.
    # Sengaja TIDAK mencakup "resep": "resep rendang gimana?" adalah pertanyaan masak umum -> penolakan biasa.
    if (re.search(r"\b(hpp|modal|margin)(nya)?\b", normalize(msg))
            and not analytics._match_menu(msg)
            and not any(re.search(rf"\b{re.escape(normalize(n))}\b", normalize(msg)) for n in menu_names)):
        return {**base, "intent": "tanya_menu_resep",
                "reply": "Menu yang ditanyakan tidak ada di daftar menu Koffie Kawan, jadi HPP dan marginnya tidak tersedia. "
                         "Coba sebut nama menu yang ada, misalnya \"HPP Kopi Susu Kawan\" atau \"resep Matcha\"."}

    # Menyebut nama bahan + kata kunci stok ("susu uht tinggal berapa?") -> tanya_stok
    # "bahan" generik juga dihitung ("bahan yang mau habis apa aja?")
    stock_names = [x.nama for x in (ctx.stock or [])] + [b["nama"] for b in bahan_info().values()] + ["bahan"]
    if _mentions_stock(msg, stock_names):
        intent, conf = "tanya_stok", max(conf, s.intent_min_confidence)
        base["intent"] = intent

    # Teks yang HANYA berisi nama menu + jumlah (mis. "yakult", "matcha 2") di chat admin = input pesanan.
    if intent != "pesan_menu" and _only_menu_and_qty(msg, menu_names):
        intent = "pesan_menu"
    # Classifier ragu tapi ada kata kerja pesanan ("mau pesan dong") -> alur pesanan; tanpa item jelas,
    # alur itu sendiri yang mengarahkan kasir ke input manual.
    if (intent == "di_luar_konteks" and conf < s.intent_min_confidence and not blocked
            and re.search(r"\b(pesan|pesanan|order|catat|beli)\b", normalize(msg))):
        intent = "pesan_menu"

    if conf < s.intent_min_confidence and intent in _INTENT_WORDS and _INTENT_WORDS[intent].search(normalize(msg)):
        conf = s.intent_min_confidence
    if conf < s.intent_min_confidence and intent not in ("sapaan", "pesan_menu", "di_luar_konteks"):
        # Classifier ragu: kalau teksnya memuat nama menu + angka, anggap pesanan (paling sering terjadi
        # di kasir); kalau tidak, minta pengguna memperjelas / pakai input manual.
        if re.search(r"\d", normalize(msg)) and any(normalize(n) in normalize(msg) for n in menu_names):
            intent = "pesan_menu"
        else:
            return {**base, "needs_manual_input": True,
                    "reply": "Maaf, saya kurang paham maksudnya. Coba tulis lebih jelas, misalnya "
                             "\"2 Kopi Susu Jawa\" untuk pesanan atau \"stok apa yang menipis?\". "
                             "Pesanan juga bisa diinput manual di halaman Kasir."}

    if intent == "pesan_menu":
        draft, fb, err = extract_order(p.message, menus, use_llm=s.llm_enabled)
        if blocked:
            draft["unknown"] = list(dict.fromkeys(draft["unknown"] + ["minuman beralkohol (tidak dijual)"]))
        return {**base, "intent": intent, "order_draft": draft, "needs_manual_input": draft["needs_manual_input"],
                "fallback_used": fb, "llm_error": err, "reply": draft_reply(draft, fb and s.llm_enabled)}

    if intent == "tanya_menu_resep":
        # Pertanyaan spesifik 1 menu (harga/resep/HPP) dijawab deterministik dari data;
        # pertanyaan umum ("menu non kopi apa aja", "paling untung") lewat RAG.
        facts = analytics.menu_facts(msg, menus)
        if facts:
            reply, fb = _phrase(msg, facts)
            return {**base, "reply": reply, "fallback_used": fb,
                    "sources": [{"source": "resep_hpp.md / menu DB", "title": "data menu"}]}
        rag = get_retriever().answer(msg)
        return {**base, "reply": rag["reply"], "sources": rag["sources"], "fallback_used": rag["fallback_used"]}

    if intent == "tanya_penjualan":
        if ctx.role != "pemilik":
            return {**base, "reply": OWNER_ONLY}
        facts, _ = analytics.sales_facts(msg, ctx.model_dump(), _today(ctx))
        reply, fb = _phrase(msg, facts)
        return {**base, "reply": reply, "fallback_used": fb}

    if intent == "tanya_stok":
        facts = analytics.stock_facts(msg, ctx.model_dump())
        reply, fb = _phrase(msg, facts)
        return {**base, "reply": reply, "fallback_used": fb}

    if intent == "sapaan":
        q = normalize(msg)
        return {**base, "reply": THANKS if re.search(r"makasih|terima kasih|thanks|thank|tq|sip|oke", q) else GREETING}

    return {**base, "reply": guardrails.REFUSAL}
