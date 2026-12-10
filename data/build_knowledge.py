"""Bangun katalog & knowledge base dari data Excel UMKM (DATA_DUMMY_CAPSTONE_dengan resep.xlsx).

Output:
  data/catalog.json      -> dipakai runtime (menu default, resep, bahan, HPP per menu)
  knowledge/*.md         -> dokumen sumber untuk RAG

HPP (modal bahan per porsi) dihitung DI SINI secara deterministik:
  biaya_bahan = takaran_per_porsi / isi_per_satuan * harga_beli
sehingga LLM tidak perlu (dan tidak boleh) menghitung angka sendiri.

Jalankan:  python data/build_knowledge.py
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
XLSX = ROOT / "data" / "raw" / "DATA_DUMMY_CAPSTONE_dengan resep.xlsx"
CATALOG = ROOT / "data" / "catalog.json"
KNOWLEDGE = ROOT / "knowledge"

# Kategori menu mengikuti seed backend (Kopi / Non-Kopi / Add-on); Excel hanya mencatat "Minuman".
NON_KOPI = {"Yakult", "Mango Yakult", "Lychee Yakult", "Kiwi Yakult", "Choco Banana", "Choco Hazelnut",
            "Choco Origin", "Chococinno", "Choco Pandan", "Redvelvet", "Matcha", "Strawberry"}
ADDON = {"Extra Espresso", "Extra Sirup"}


def rupiah(n: float) -> str:
    return "Rp" + f"{round(n):,}".replace(",", ".")


def sheet_rows(wb, name: str) -> list[dict]:
    ws = wb[name]
    rows = list(ws.iter_rows(values_only=True))
    header = [str(h).strip() for h in rows[0]]
    out = []
    for r in rows[1:]:
        if r is None or all(v is None for v in r):
            continue
        out.append(dict(zip(header, r)))
    return out


def to_date(v) -> str:
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, (int, float)):  # serial Excel
        return (datetime(1899, 12, 30) + timedelta(days=int(v))).date().isoformat()
    return str(v)


def main() -> None:
    wb = load_workbook(XLSX, data_only=True)
    menu_rows = sheet_rows(wb, "Data Menu")
    bahan_rows = sheet_rows(wb, "Data Bahan Baku")
    resep_rows = sheet_rows(wb, "Data Resep")
    trx_rows = sheet_rows(wb, "Data Transaksi")

    menus = []
    for r in menu_rows:
        nama = str(r["Nama Menu"]).strip()
        menus.append({
            "id": f"m{int(r['No'])}",  # sama dengan seed backend & frontend (m1..m26)
            "kode": r["ID Menu"],
            "nama": nama,
            "kategori": "Add-on" if nama in ADDON else ("Non-Kopi" if nama in NON_KOPI else "Kopi"),
            "harga": int(r["Harga(Rp)"]),
            "aktif": True,
        })

    bahan = {}
    for r in bahan_rows:
        bahan[r["ID Bahan Baku"]] = {
            "kode": r["ID Bahan Baku"],
            "nama": str(r["Nama Bahan Baku"]).strip(),
            "kategori": r["Kategori"],
            "satuan": r["Satuan"],
            "satuan_resep": r["Satuan Resep"],
            "isi_per_satuan": float(r["Isi per Satuan"]),
            "harga_beli": float(r["Harga Beli(Rp)"]),
        }

    resep: dict[str, list[dict]] = {}
    for r in resep_rows:
        b = bahan[r["ID Bahan Baku"]]
        takaran = float(r["Takaran per Porsi"])
        biaya = takaran / b["isi_per_satuan"] * b["harga_beli"]
        resep.setdefault(r["ID Menu"], []).append({
            "bahan": b["nama"], "takaran": takaran, "satuan": r["Satuan Resep"], "biaya": round(biaya, 1),
        })

    for m in menus:
        items = resep.get(m["kode"], [])
        m["resep"] = items
        m["hpp"] = round(sum(i["biaya"] for i in items))
        m["margin"] = m["harga"] - m["hpp"]

    transaksi = [{
        "tanggal": to_date(r["Tanggal"]), "id": r["ID Transaksi"], "menu": r["Nama Menu"],
        "jumlah": int(r["Jumlah"]), "total": int(r["Total(Rp)"]),
        "metode": r["Metode Pembayaran"], "melayani": r["Yang Melayani"],
    } for r in trx_rows]

    catalog = {"source": XLSX.name, "menus": menus, "bahan": list(bahan.values()), "transaksi_contoh": transaksi}
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------------- knowledge base (markdown, 1 chunk per bagian "## ") ----------------
    KNOWLEDGE.mkdir(exist_ok=True)
    lines = ["# Daftar Menu Koffie Kawan", "",
             "Semua menu adalah minuman non-alkohol. Harga dalam Rupiah per gelas.", ""]
    for kat in ["Kopi", "Non-Kopi", "Add-on"]:
        lines.append(f"## Menu kategori {kat}")
        for m in menus:
            if m["kategori"] == kat:
                lines.append(f"- {m['nama']} ({m['kode']}): {rupiah(m['harga'])}")
        lines.append("")
    (KNOWLEDGE / "menu.md").write_text("\n".join(lines), encoding="utf-8")

    lines = ["# Resep dan HPP (Modal Bahan) per Menu", "",
             "HPP dihitung dari takaran per porsi x harga beli bahan (sumber: sheet Data Resep & Data Bahan Baku).", ""]
    for m in menus:
        lines.append(f"## Resep {m['nama']}")
        lines.append(f"Harga jual {rupiah(m['harga'])}; HPP bahan {rupiah(m['hpp'])}; "
                     f"margin kotor {rupiah(m['margin'])} per gelas.")
        if m["resep"]:
            lines.append("Bahan per porsi: " + "; ".join(
                f"{i['bahan']} {i['takaran']:g} {i['satuan']} ({rupiah(i['biaya'])})" for i in m["resep"]) + ".")
        lines.append("")
    (KNOWLEDGE / "resep_hpp.md").write_text("\n".join(lines), encoding="utf-8")

    lines = ["# Bahan Baku Koffie Kawan", ""]
    for b in bahan.values():
        lines.append(f"## Bahan {b['nama']}")
        lines.append(f"Kode {b['kode']}, kategori {b['kategori']}. Dibeli per {b['satuan']} "
                     f"(isi {b['isi_per_satuan']:g} {b['satuan_resep']}) seharga {rupiah(b['harga_beli'])}.")
        dipakai = [m["nama"] for m in menus if any(i["bahan"] == b["nama"] for i in m["resep"])]
        if dipakai:
            lines.append("Dipakai untuk: " + ", ".join(dipakai) + ".")
        lines.append("")
    (KNOWLEDGE / "bahan.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"catalog.json: {len(menus)} menu, {len(bahan)} bahan, {len(resep_rows)} baris resep, "
          f"{len(transaksi)} transaksi contoh")
    for m in menus[:3]:
        print(f"  {m['nama']}: harga {m['harga']}, HPP {m['hpp']}")


if __name__ == "__main__":
    main()
