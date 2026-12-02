import html
import json
import os
import secrets
import threading
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from layanan import RepoNilai, ServiceNilai

# Akun latihan untuk pengujian login (TC-01 s.d. TC-05)
USERS = {
    "student01": "123456",
}

# Pesan validasi login (untuk demo merah-ke-hijau, ubah PESAN_PASSWORD_SALAH)
PESAN_FIELD_KOSONG = "Field tidak boleh kosong"
PESAN_USERNAME_TIDAK_DITEMUKAN = "Username tidak ditemukan"
PESAN_PASSWORD_SALAH = "Password salah"


class RepoGagal:
    """Stub database gagal (dipicu oleh header X-Simulasi: db-gagal)."""

    def simpan(self, nim, status):
        raise RuntimeError("Simulasi kegagalan database")

    def ambil(self, nim):
        raise RuntimeError("Simulasi kegagalan database")


def _halaman_login(pesan=""):
    pesan_html = (
        f'<p id="pesan" class="error">{html.escape(pesan)}</p>'
        if pesan
        else '<p id="pesan" class="error" hidden></p>'
    )
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Login - Portal Mahasiswa</title>
  <style>
    body {{
      font-family: system-ui, -apple-system, sans-serif;
      background: #f5f3ee;
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      margin: 0;
    }}
    .card {{
      background: #fff;
      padding: 2rem;
      border-radius: 12px;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
      width: 100%;
      max-width: 360px;
    }}
    h1 {{
      margin-top: 0;
      color: #8c5a00;
      font-size: 1.5rem;
    }}
    label {{
      display: block;
      margin: 0.75rem 0 0.25rem;
      font-weight: 600;
      font-size: 0.9rem;
    }}
    input {{
      width: 100%;
      padding: 0.6rem;
      border: 1px solid #ccc;
      border-radius: 6px;
      box-sizing: border-box;
    }}
    button {{
      margin-top: 1.25rem;
      width: 100%;
      padding: 0.7rem;
      background: #9c6600;
      color: #fff;
      border: none;
      border-radius: 6px;
      font-size: 1rem;
      cursor: pointer;
    }}
    button:hover {{
      background: #7c5000;
    }}
    .error {{
      color: #b42318;
      background: #fef3f2;
      border: 1px solid #fecdca;
      padding: 0.6rem;
      border-radius: 6px;
      margin-top: 1rem;
      font-size: 0.9rem;
    }}
  </style>
</head>
<body>
  <main class="card">
    <h1>Login Mahasiswa</h1>
    <form method="POST" action="/login">
      <label for="username">Username</label>
      <input id="username" name="username" type="text" autocomplete="username" />

      <label for="password">Password</label>
      <input id="password" name="password" type="password" autocomplete="current-password" />

      <button id="btn-login" type="submit">Login</button>
    </form>
    {pesan_html}
  </main>
</body>
</html>
"""


def _halaman_dashboard(username):
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dashboard - Portal Mahasiswa</title>
  <style>
    body {{
      font-family: system-ui, -apple-system, sans-serif;
      background: #f5f3ee;
      margin: 0;
      padding: 2rem;
    }}
    .card {{
      background: #fff;
      padding: 2rem;
      border-radius: 12px;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
      max-width: 520px;
      margin: 0 auto;
    }}
    h1 {{
      margin-top: 0;
      color: #8c5a00;
    }}
    button {{
      padding: 0.6rem 1.2rem;
      border: none;
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.95rem;
    }}
    #btn-logout {{
      background: #b42318;
      color: #fff;
    }}
    #kotak-konfirmasi {{
      margin-top: 1rem;
      padding: 1rem;
      background: #fef3f2;
      border: 1px solid #fecdca;
      border-radius: 8px;
    }}
    #btn-konfirmasi {{
      background: #b42318;
      color: #fff;
      margin-right: 0.5rem;
    }}
    #btn-batal {{
      background: #e5e7eb;
      color: #111827;
    }}
  </style>
</head>
<body>
  <main class="card">
    <h1 id="judul">Dashboard</h1>
    <p>Selamat datang, <strong id="pengguna">{html.escape(username)}</strong>.</p>

    <button id="btn-logout" type="button" onclick="tampilkanKonfirmasi()">Logout</button>

    <div id="kotak-konfirmasi" hidden>
      <p>Apakah Anda yakin ingin keluar?</p>
      <form method="POST" action="/logout" style="display:inline;">
        <button id="btn-konfirmasi" type="submit">Ya, Logout</button>
      </form>
      <button id="btn-batal" type="button" onclick="sembunyikanKonfirmasi()">Batal</button>
    </div>
  </main>

  <script>
    function tampilkanKonfirmasi() {{
      document.getElementById('kotak-konfirmasi').hidden = false;
    }}
    function sembunyikanKonfirmasi() {{
      document.getElementById('kotak-konfirmasi').hidden = true;
    }}
  </script>
</body>
</html>
"""


def _is_valid_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def make_handler(repo, sessions, sessions_lock):
    class AppHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            if os.environ.get("APP_QUIET") != "1":
                super().log_message(format, *args)

        def _get_session_id(self):
            raw_cookie = self.headers.get("Cookie", "")
            if not raw_cookie:
                return None
            jar = cookies.SimpleCookie()
            jar.load(raw_cookie)
            morsel = jar.get("session_id")
            return morsel.value if morsel else None

        def _get_logged_in_user(self):
            sid = self._get_session_id()
            if not sid:
                return None
            with sessions_lock:
                return sessions.get(sid)

        def _send_html(self, body, status=200, extra_headers=None):
            encoded = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            if extra_headers:
                for key, val in extra_headers:
                    self.send_header(key, val)
            self.end_headers()
            self.wfile.write(encoded)

        def _send_json(self, payload, status=200):
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _redirect(self, location, extra_headers=None):
            self.send_response(302)
            self.send_header("Location", location)
            if extra_headers:
                for key, val in extra_headers:
                    self.send_header(key, val)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _read_body(self):
            length = int(self.headers.get("Content-Length", "0") or 0)
            return self.rfile.read(length) if length > 0 else b""

        def do_GET(self):
            path = urlparse(self.path).path

            if path == "/":
                self._send_html(_halaman_login())
                return

            if path == "/dashboard":
                user = self._get_logged_in_user()
                if not user:
                    self._redirect("/")
                    return
                self._send_html(_halaman_dashboard(user))
                return

            if path == "/logout":
                self._handle_logout()
                return

            if path.startswith("/api/nilai/"):
                nim = path[len("/api/nilai/") :].strip()
                if not nim:
                    self._send_json({"error": "NIM tidak valid"}, status=400)
                    return
                status = repo.ambil(nim)
                if status is None:
                    self._send_json({"error": "Data tidak ditemukan"}, status=404)
                    return
                self._send_json({"nim": nim, "status": status}, status=200)
                return

            self._send_json({"error": "Endpoint tidak ditemukan"}, status=404)

        def do_POST(self):
            path = urlparse(self.path).path

            if path in ("/", "/login"):
                raw = self._read_body().decode("utf-8", errors="replace")
                form = parse_qs(raw, keep_blank_values=True)
                username = form.get("username", [""])[0].strip()
                password = form.get("password", [""])[0]

                if not username or not password:
                    self._send_html(_halaman_login(PESAN_FIELD_KOSONG), status=200)
                    return

                if username not in USERS:
                    self._send_html(
                        _halaman_login(PESAN_USERNAME_TIDAK_DITEMUKAN), status=200
                    )
                    return

                if USERS[username] != password:
                    self._send_html(_halaman_login(PESAN_PASSWORD_SALAH), status=200)
                    return

                sid = secrets.token_hex(16)
                with sessions_lock:
                    sessions[sid] = username
                self._redirect(
                    "/dashboard",
                    extra_headers=[
                        ("Set-Cookie", f"session_id={sid}; Path=/; HttpOnly; SameSite=Lax")
                    ],
                )
                return

            if path == "/logout":
                self._handle_logout()
                return

            if path == "/api/nilai":
                self._handle_post_nilai()
                return

            self._send_json({"error": "Endpoint tidak ditemukan"}, status=404)

        def _handle_logout(self):
            sid = self._get_session_id()
            if sid:
                with sessions_lock:
                    sessions.pop(sid, None)
            self._redirect(
                "/",
                extra_headers=[
                    ("Set-Cookie", "session_id=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
                ],
            )

        def _handle_post_nilai(self):
            raw = self._read_body()
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json({"error": "Format JSON tidak valid"}, status=400)
                return

            if not isinstance(data, dict):
                self._send_json({"error": "Body harus berupa objek JSON"}, status=400)
                return

            wajib = ("nim", "tugas", "uts", "uas")
            if any(field not in data for field in wajib):
                self._send_json(
                    {"error": "Field wajib: nim, tugas, uts, uas"}, status=400
                )
                return

            nim = data["nim"]
            tugas = data["tugas"]
            uts = data["uts"]
            uas = data["uas"]

            if (
                not isinstance(nim, str)
                or not nim.strip()
                or not _is_valid_number(tugas)
                or not _is_valid_number(uts)
                or not _is_valid_number(uas)
            ):
                self._send_json(
                    {"error": "Tipe data nim/tugas/uts/uas tidak valid"}, status=400
                )
                return

            simulasi = (self.headers.get("X-Simulasi") or "").strip().lower()
            target_repo = RepoGagal() if simulasi == "db-gagal" else repo
            layanan = ServiceNilai(target_repo)

            try:
                status = layanan.proses(nim, tugas, uts, uas)
            except RuntimeError as err:
                self._send_json({"error": str(err)}, status=503)
                return

            if status.startswith("Error:"):
                self._send_json({"error": status}, status=422)
                return

            self._send_json({"nim": nim, "status": status}, status=200)

    return AppHandler


def create_server(host="127.0.0.1", port=8000, repo=None):
    repo = repo if repo is not None else RepoNilai()
    sessions = {}
    sessions_lock = threading.Lock()
    handler_cls = make_handler(repo, sessions, sessions_lock)
    server = ThreadingHTTPServer((host, port), handler_cls)
    server.repo = repo
    server.sessions = sessions
    return server


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = create_server(host=host, port=port)
    print(f"Server berjalan di http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()
