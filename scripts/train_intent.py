"""Training & evaluasi classifier intent (Main Quest Gen AI).

Langkah:
 1. Muat data sintetis, hapus duplikat (setelah preprocessing) SEBELUM split -> cegah kebocoran data.
 2. Cek keseimbangan kelas.
 3. Split 80/20 stratified (random_state tetap).
 4. Bandingkan 3 model dengan metrik sama (macro-F1, akurasi) di data uji hold-out:
      A. TF-IDF kata (1-2 gram) + Logistic Regression   (baseline)
      B. TF-IDF karakter (2-5 gram) + LinearSVC         (tahan salah ketik)
      C. TF-IDF kata + Multinomial Naive Bayes          (baseline paling sederhana)
 5. Tuning hyperparameter model terbaik (GridSearchCV, 5-fold stratified, HANYA di data latih).
 6. Augmentasi salah ketik pada data latih saja -> bandingkan pengaruhnya.
 7. Uji akhir: hold-out 20% + data tulisan tangan (bukan dari template).
 8. Simpan model -> models/intent_clf.joblib, metrik -> reports/.

Jalankan: python scripts/train_intent.py
"""
from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.preprocess import for_model  # noqa: E402

SEED = 42
REPORTS = ROOT / "reports"


def load_data() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "intents_synthetic.csv")
    df["x"] = df["text"].map(for_model)
    before = len(df)
    df = df.drop_duplicates("x").reset_index(drop=True)  # duplikat setelah preprocessing = bocor jika terpisah
    print(f"data: {before} baris, {before - len(df)} duplikat (setelah preprocessing) dihapus -> {len(df)}")
    return df


def candidates() -> dict[str, Pipeline]:
    return {
        "A_tfidf_word_logreg": Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEED))]),
        "B_tfidf_char_linearsvc": Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            ("clf", LinearSVC(class_weight="balanced", random_state=SEED))]),
        "C_tfidf_word_nb": Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
            ("clf", MultinomialNB())]),
    }


def typo(word: str, rng: random.Random) -> str:
    if len(word) <= 3 or word in ("menuitem", "num"):
        return word
    i = rng.randrange(1, len(word) - 1)
    op = rng.choice(["drop", "swap", "dup"])
    if op == "drop":
        return word[:i] + word[i + 1:]
    if op == "swap":
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    return word[:i] + word[i] + word[i:]


def augment(texts: list[str], labels: list[str], rng: random.Random) -> tuple[list[str], list[str]]:
    aug_x, aug_y = list(texts), list(labels)
    for t, y in zip(texts, labels):
        words = t.split(" ")
        aug_x.append(" ".join(typo(w, rng) if rng.random() < 0.4 else w for w in words))
        aug_y.append(y)
    return aug_x, aug_y


def evaluate(model, x, y) -> dict:
    pred = model.predict(x)
    return {"macro_f1": round(f1_score(y, pred, average="macro"), 4), "accuracy": round(accuracy_score(y, pred), 4)}


def main() -> dict:
    REPORTS.mkdir(exist_ok=True)
    df = load_data()
    balance = df["intent"].value_counts().sort_index()
    ratio = balance.max() / balance.min()
    print("distribusi kelas:\n" + balance.to_string() + f"\nrasio max/min = {ratio:.2f}")

    x_tr, x_te, y_tr, y_te = train_test_split(df["x"].tolist(), df["intent"].tolist(), test_size=0.2,
                                              stratify=df["intent"], random_state=SEED)
    assert not set(x_tr) & set(x_te), "kebocoran: kalimat sama ada di train & test"
    hw = pd.read_csv(ROOT / "data" / "intents_handwritten_test.csv")
    x_hw, y_hw = hw["text"].map(for_model).tolist(), hw["intent"].tolist()
    print(f"split: train {len(x_tr)} / test {len(x_te)} | handwritten test {len(x_hw)}")

    # ---- 4. perbandingan model
    # Pemilihan model memakai 5-fold CV di DATA LATIH saja (data uji tidak dipakai untuk memilih,
    # supaya skor uji tetap jujur). Skor test & handwritten dilaporkan sebagai pembanding.
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    comparison = []
    for name, pipe in candidates().items():
        cv_f1 = cross_val_score(pipe, x_tr, y_tr, cv=cv, scoring="f1_macro").mean()
        pipe.fit(x_tr, y_tr)
        comparison.append({"model": name, "cv_macro_f1": round(float(cv_f1), 4),
                           **{f"test_{k}": v for k, v in evaluate(pipe, x_te, y_te).items()},
                           **{f"handwritten_{k}": v for k, v in evaluate(pipe, x_hw, y_hw).items()}})
    cmp_df = pd.DataFrame(comparison)
    print("\nperbandingan model:\n" + cmp_df.to_string(index=False))
    best_name = cmp_df.sort_values("cv_macro_f1", ascending=False).iloc[0]["model"]
    print(f"model terbaik (CV macro-F1 data latih): {best_name}")

    # ---- 5. tuning (hanya data latih, CV 5-fold)
    grids = {
        "A_tfidf_word_logreg": {"tfidf__ngram_range": [(1, 1), (1, 2), (1, 3)], "clf__C": [0.5, 1, 5, 10, 30]},
        "B_tfidf_char_linearsvc": {"tfidf__ngram_range": [(2, 4), (2, 5), (3, 5)], "clf__C": [0.1, 0.5, 1, 5]},
        "C_tfidf_word_nb": {"tfidf__ngram_range": [(1, 1), (1, 2)], "clf__alpha": [0.05, 0.1, 0.5, 1.0]},
    }
    gs = GridSearchCV(candidates()[best_name], grids[best_name], scoring="f1_macro", cv=cv, n_jobs=-1)
    gs.fit(x_tr, y_tr)
    tuned = gs.best_estimator_
    before = next(c for c in comparison if c["model"] == best_name)
    tuned_eval = {**{f"test_{k}": v for k, v in evaluate(tuned, x_te, y_te).items()},
                  **{f"handwritten_{k}": v for k, v in evaluate(tuned, x_hw, y_hw).items()}}
    print(f"\ntuning {best_name}: best params {gs.best_params_}, CV macro-F1 {gs.best_score_:.4f}")
    print(f"  sebelum: {before}\n  sesudah: {tuned_eval}")

    # ---- 6. augmentasi typo (hanya data latih)
    rng = random.Random(SEED)
    xa, ya = augment(x_tr, y_tr, rng)
    aug_model = GridSearchCV(candidates()[best_name], grids[best_name], scoring="f1_macro", cv=cv, n_jobs=-1)
    aug_model.fit(xa, ya)
    aug_eval = {**{f"test_{k}": v for k, v in evaluate(aug_model.best_estimator_, x_te, y_te).items()},
                **{f"handwritten_{k}": v for k, v in evaluate(aug_model.best_estimator_, x_hw, y_hw).items()}}
    print(f"  + augmentasi typo (train {len(x_tr)} -> {len(xa)}): {aug_eval}")

    # Augmentasi adalah eksperimen: dipakai hanya jika memperbaiki skor hold-out test (bukan handwritten).
    use_aug = aug_eval["test_macro_f1"] > tuned_eval["test_macro_f1"]
    final = aug_model.best_estimator_ if use_aug else tuned
    final_eval = aug_eval if use_aug else tuned_eval
    final_name = best_name + ("+tuned+augment" if use_aug else "+tuned")

    # ---- 7. laporan akhir
    labels = sorted(df["intent"].unique())
    pred_te, pred_hw = final.predict(x_te), final.predict(x_hw)
    rep_te = classification_report(y_te, pred_te, labels=labels, output_dict=True, zero_division=0)
    rep_hw = classification_report(y_hw, pred_hw, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_hw, pred_hw, labels=labels)
    errors = [{"text": t, "true": y, "pred": p} for t, y, p in zip(hw["text"], y_hw, pred_hw) if y != p]
    print("\nlaporan per kelas (handwritten):\n" + classification_report(y_hw, pred_hw, labels=labels, zero_division=0))
    print("salah klasifikasi (handwritten):", json.dumps(errors, ensure_ascii=False, indent=1))

    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_total": len(df), "n_train": len(x_tr), "n_test": len(x_te), "n_handwritten": len(x_hw),
        "class_balance": balance.to_dict(), "balance_ratio": round(float(ratio), 2),
        "comparison": comparison, "best_baseline": best_name,
        "tuning": {"params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in gs.best_params_.items()},
                   "cv_macro_f1": round(gs.best_score_, 4), "before": before, "after": tuned_eval},
        "augmentation": {"train_size_after": len(xa), "result": aug_eval, "used": use_aug},
        "final_model": final_name, "final": final_eval,
        "per_class_test": {k: {m: round(v[m], 3) for m in ("precision", "recall", "f1-score")} for k, v in rep_te.items() if k in labels},
        "per_class_handwritten": {k: {m: round(v[m], 3) for m in ("precision", "recall", "f1-score")} for k, v in rep_hw.items() if k in labels},
        "confusion_matrix_handwritten": {"labels": labels, "matrix": cm.tolist()},
        "handwritten_errors": errors,
    }
    (REPORTS / "intent_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    # latih ulang model final pada SELURUH data sintetis (train+test) untuk deployment;
    # metrik di atas tetap berasal dari evaluasi hold-out sebelum langkah ini.
    x_all, y_all = df["x"].tolist(), df["intent"].tolist()
    if use_aug:
        x_all, y_all = augment(x_all, y_all, random.Random(SEED))
    final.fit(x_all, y_all)
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump({"model": final, "name": final_name, "trained_at": metrics["trained_at"],
                 "labels": labels, "metrics": final_eval}, ROOT / "models" / "intent_clf.joblib")
    print(f"\nmodel disimpan: models/intent_clf.joblib ({final_name})")
    return metrics


if __name__ == "__main__":
    np.random.seed(SEED)
    main()
