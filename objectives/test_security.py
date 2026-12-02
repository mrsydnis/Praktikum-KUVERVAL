import http.client
import threading
from urllib.parse import urlencode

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


def _request(host, port, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection(host, port, timeout=5)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        content = resp.read().decode("utf-8", errors="replace")
        return resp.status, dict(resp.getheaders()), content
    finally:
        conn.close()


def test_input_sqli_ditolak(server_url):
    host, port = server_url
    payload = urlencode({"username": "' OR '1'='1", "password": "' OR '1'='1"})
    status, headers, body = _request(
        host,
        port,
        "POST",
        "/login",
        body=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert status == 200
    assert headers.get("Location") != "/dashboard"
    assert "Dashboard" not in body


def test_dashboard_tidak_terbuka_tanpa_login(server_url):
    host, port = server_url
    status, headers, _ = _request(host, port, "GET", "/dashboard")
    assert status == 302
    assert headers.get("Location") == "/"


def test_sesi_berakhir_setelah_logout(server_url):
    host, port = server_url
    payload = urlencode({"username": "student01", "password": "123456"})
    status, headers, _ = _request(
        host,
        port,
        "POST",
        "/login",
        body=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert status == 302
    assert headers.get("Location") == "/dashboard"

    cookie = headers.get("Set-Cookie", "").split(";")[0]
    assert cookie.startswith("session_id=")

    # Sebelum logout: dashboard bisa diakses
    status_ok, _, body_ok = _request(
        host, port, "GET", "/dashboard", headers={"Cookie": cookie}
    )
    assert status_ok == 200
    assert "Dashboard" in body_ok

    # Logout dengan sesi tersebut
    status_out, _, _ = _request(
        host, port, "POST", "/logout", headers={"Cookie": cookie}
    )
    assert status_out == 302

    # Setelah logout: cookie lama tidak lagi berlaku
    status_after, headers_after, _ = _request(
        host, port, "GET", "/dashboard", headers={"Cookie": cookie}
    )
    assert status_after == 302
    assert headers_after.get("Location") == "/"
