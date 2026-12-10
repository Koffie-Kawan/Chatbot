"""Uji asap AI-service yang sudah jalan (lokal atau Hugging Face Spaces).

  python scripts/smoke_test.py http://localhost:8000 <INTERNAL_SERVICE_KEY>
  python scripts/smoke_test.py https://<user>-koffie-kawan-ai.hf.space <INTERNAL_SERVICE_KEY>

Keluar dengan kode 0 bila semua pemeriksaan OK.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

MENUS = [{"id": "m2", "nama": "Kopi Susu Jawa", "harga": 21000}, {"id": "m16", "nama": "Americano", "harga": 21000}]


def _call(url: str, body: dict | None = None, key: str | None = None) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-Internal-Service-Key"] = key
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def main(base_url: str, key: str) -> int:
    base = base_url.rstrip("/")
    inf = f"{base}/internal/v1/inference"

    def chat(msg: str, k: str | None = key) -> tuple[int, dict]:
        return _call(inf, {"task": "chat", "payload": {"message": msg, "context": {"role": "kasir", "menus": MENUS}}}, k)

    checks = []
    st, b = _call(f"{base}/health")
    checks.append(("health", st == 200 and b.get("status") == "ok"))
    st, _ = chat("halo", k=None)
    checks.append(("tanpa key ditolak 401", st == 401))
    st, b = chat("2 kopsu jawa 1 amer an. Budi")
    r = b.get("result") or {}
    checks.append(("pesanan jadi draft Rp63.000", st == 200 and r.get("intent") == "pesan_menu"
                   and (r.get("order_draft") or {}).get("total") == 63000))
    st, b = chat("jual bir gak?")
    checks.append(("alkohol ditolak", st == 200 and (b.get("result") or {}).get("intent") == "di_luar_konteks"))

    for name, ok in checks:
        print(f"{'OK   ' if ok else 'GAGAL'} {name}")
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
