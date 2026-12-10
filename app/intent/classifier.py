"""Classifier intent (model Main Quest) untuk routing chat ke alur yang sesuai."""
from __future__ import annotations

import logging
from functools import lru_cache

import joblib

from app.config import get_settings
from app.preprocess import for_model

log = logging.getLogger("ai.intent")
INTENTS = ["pesan_menu", "tanya_menu_resep", "tanya_penjualan", "tanya_stok", "sapaan", "di_luar_konteks"]


@lru_cache
def _bundle() -> dict:
    return joblib.load(get_settings().intent_model_path)


def model_info() -> dict:
    b = _bundle()
    return {"name": b.get("name"), "trained_at": b.get("trained_at"), "metrics": b.get("metrics", {})}


def classify(text: str, menu_names: list[str] | None = None) -> dict:
    """Return {intent, confidence, probs}. confidence rendah -> pemanggil boleh alihkan ke input manual."""
    b = _bundle()
    model = b["model"]
    x = [for_model(text, menu_names)]
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(x)[0]
    else:  # LinearSVC: softmax dari decision function sebagai skor kepercayaan
        import numpy as np

        d = model.decision_function(x)[0]
        e = np.exp(d - d.max())
        probs = e / e.sum()
    classes = list(model.classes_)
    best = int(probs.argmax())
    return {"intent": classes[best], "confidence": round(float(probs[best]), 3),
            "probs": {c: round(float(p), 3) for c, p in zip(classes, probs)}}
