import http.client
import json
import threading

import pytest
from app_login import create_server


@pytest.fixture()
def server_url():
    server = create_server(host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield ("127.0.0.1", port)
    server.shutdown()
    server.server_close()


def _json_request(host, port, method, path, payload=None, headers=None):
    conn = http.client.HTTPConnection(host, port, timeout=5)
    req_headers = dict(headers or {})
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    try:
        conn.request(method, path, body=body, headers=req_headers)
        resp = conn.getresponse()
        data = json.loads(resp.read().decode("utf-8"))
        return resp.status, data
    finally:
        conn.close()


def test_pemulihan_setelah_database_gagal(server_url):
    host, port = server_url

    # 1. Simulasikan gangguan database
    status_gagal, body_gagal = _json_request(
        host,
        port,
        "POST",
        "/api/nilai",
        payload={"nim": "099", "tugas": 80, "uts": 80, "uas": 80},
        headers={"X-Simulasi": "db-gagal"},
    )
    assert status_gagal == 503
    assert "error" in body_gagal

    # 2. Pastikan data gagal tidak tersimpan
    status_cek, _ = _json_request(host, port, "GET", "/api/nilai/099")
    assert status_cek == 404

    # 3. Setelah gangguan selesai, request normal harus kembali berhasil
    status_pulih, body_pulih = _json_request(
        host,
        port,
        "POST",
        "/api/nilai",
        payload={"nim": "099", "tugas": 80, "uts": 80, "uas": 80},
    )
    assert status_pulih == 200
    assert body_pulih == {"nim": "099", "status": "Lulus"}

    status_akhir, body_akhir = _json_request(host, port, "GET", "/api/nilai/099")
    assert status_akhir == 200
    assert body_akhir == {"nim": "099", "status": "Lulus"}
