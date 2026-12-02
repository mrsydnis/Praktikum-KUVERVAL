"""Uji beban sederhana (Performance & Stress Testing - Slide 71).

Menjalankan request paralel untuk 1, 10, dan 50 pengguna ke endpoint /api/nilai
dan melaporkan jumlah gagal serta latensi p95 (dalam milidetik).
"""

import concurrent.futures
import json
import math
import os
import sys
import threading
import time
import urllib.error
import urllib.request

# Pastikan modul di root folder bisa diimpor saat dijalankan via `python objectives/uji_beban.py`
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app_login import create_server  # noqa: E402

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000")
JUMLAH_PENGGUNA = [1, 10, 50]
REQUEST_PER_PENGGUNA = 20


def _server_aktif(url):
    try:
        with urllib.request.urlopen(url, timeout=1) as resp:
            return resp.status < 500
    except Exception:
        return False


def _kirim_satu_request(url, idx):
    body = json.dumps(
        {"nim": f"load-{idx}", "tugas": 80, "uts": 75, "uas": 85}
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{url}/api/nilai",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    mulai = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
            ok = resp.status == 200
    except Exception:
        ok = False
    durasi_ms = (time.perf_counter() - mulai) * 1000
    return ok, durasi_ms


def _hitung_p95(daftar_ms):
    if not daftar_ms:
        return 0.0
    terurut = sorted(daftar_ms)
    indeks = max(0, math.ceil(0.95 * len(terurut)) - 1)
    return terurut[indeks]


def jalankan_skenario(url, jumlah_pengguna):
    total_request = max(jumlah_pengguna, jumlah_pengguna * REQUEST_PER_PENGGUNA)
    gagal = 0
    latensi = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=jumlah_pengguna) as pool:
        futures = [
            pool.submit(_kirim_satu_request, url, i) for i in range(total_request)
        ]
        for fut in concurrent.futures.as_completed(futures):
            ok, durasi_ms = fut.result()
            if not ok:
                gagal += 1
            latensi.append(durasi_ms)

    p95 = _hitung_p95(latensi)
    print(f"{jumlah_pengguna:2d} pengguna | gagal {gagal:2d} | p95 {p95:7.1f} ms")


def main():
    embedded_server = None
    target_url = BASE_URL

    if not _server_aktif(target_url):
        os.environ["APP_QUIET"] = "1"
        embedded_server = create_server(host="127.0.0.1", port=0)
        port = embedded_server.server_address[1]
        target_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=embedded_server.serve_forever, daemon=True)
        thread.start()

    try:
        for pengguna in JUMLAH_PENGGUNA:
            jalankan_skenario(target_url, pengguna)
    finally:
        if embedded_server is not None:
            embedded_server.shutdown()
            embedded_server.server_close()


if __name__ == "__main__":
    main()
