# Praktikum Pertemuan 14 — Automatic Testing

Repository ini adalah paket praktikum siap pakai untuk **Pertemuan 14: Otomasi Test Levels dan Objectives of Testing** (Rekayasa Perangkat Lunak, Universitas Pendidikan Indonesia).

## Struktur Folder

```text
.
├── nilai.py                              # Unit yang diuji: hitung_nilai_akhir(tugas, uts, uas)
├── layanan.py                            # RepoNilai (SQLite in-memory) & ServiceNilai
├── app_login.py                          # Aplikasi web login + REST API /api/nilai (port 8000)
├── unit/
│   ├── test_whitebox.py                  # WB-01 s.d. WB-06 (pytest parametrize)
│   └── test_boundary.py                  # Boundary Value Analysis (BVA)
├── integration/
│   ├── test_top_down.py                  # Top-down integration testing dengan Mock/Stub
│   └── test_bottom_up.py                 # Bottom-up integration testing dengan SQLite asli
├── objectives/
│   ├── test_security.py                  # Security testing (SQLi, proteksi dashboard, sesi logout)
│   ├── test_recovery.py                  # Recovery testing (simulasi DB gagal -> pulih)
│   ├── test_back_to_back.py              # Back-to-back testing
│   └── uji_beban.py                      # Performance & stress testing (1, 10, 50 pengguna)
├── acceptance/
│   └── login.feature                     # Kriteria penerimaan (Gherkin)
├── postman/
│   └── lab14.postman_collection.json     # Koleksi API-01 s.d. API-06
├── cypress/
│   └── e2e/
│       └── login.cy.js                   # System E2E testing (TC-01 s.d. TC-05)
├── .github/
│   └── workflows/
│       └── pipeline.yml                  # Pipeline CI/CD 5 tahap (Unit -> Integration -> API -> E2E -> Deploy)
├── cypress.config.js
├── package.json
├── pytest.ini
└── requirements.txt
```

## Prasyarat & Instalasi

- Python 3.12+ (disarankan 3.13 / 3.14)
- Node.js 22, 24, atau >= 26
- Browser Chrome (untuk Cypress)

```bash
# 1. Dependensi Python
pip install -r requirements.txt

# 2. Dependensi Node & Cypress
npm install
npx cypress install

# 3. Postman CLI (untuk menjalankan koleksi API dari terminal)
npm install -g postman-cli
```

---

## Panduan Menjalankan Praktikum

### 1. Unit Testing (`pytest`)

```bash
python -m pytest unit -v
# atau khusus white-box:
python -m pytest unit/test_whitebox.py -v
```

> **Catatan bug latihan (Slide 22–23 & 65–66):**
> `nilai.py` sengaja masih memakai rumus `(0.3 * tugas) + (0.3 * uts) + (0.4 * uas)`.
> Pada input `(60, 92, 36)`, hasil floating-point adalah `59.99999999999999` sehingga dianggap `"Tidak Lulus"`.

### 2. Integration & Objectives Testing (`pytest`)

```bash
python -m pytest integration objectives -v
```

### 3. API Testing dengan Postman / Postman CLI

Jalankan aplikasi pada **Terminal 1**:

```bash
python app_login.py
```

Aplikasi berjalan di `http://127.0.0.1:8000`.

- **Lewat aplikasi Postman:** import file `postman/lab14.postman_collection.json`, pilih `API-01`, lalu klik **Send** (atau jalankan semua via **Collection Runner**).
- **Lewat terminal (Terminal 2):**

```bash
postman collection run postman/lab14.postman_collection.json
```

Skenario yang diuji:

| ID | Skenario | Endpoint | Status Harapan |
| :--- | :--- | :--- | :--- |
| API-01 | Simpan nilai valid | `POST /api/nilai` (`001`: 80, 70, 90) | `200`, `Lulus` |
| API-02 | Data tersimpan | `GET /api/nilai/001` | `200`, `Lulus` |
| API-03 | Di luar rentang | `POST /api/nilai` (`tugas`: 101) | `422` |
| API-04 | Data tidak lengkap | `POST /api/nilai` (tanpa `uas`) | `400` |
| API-05 | Database gagal | `POST /api/nilai` + header `X-Simulasi: db-gagal` | `503` |
| API-06 | Gagal = tidak tersimpan | `GET /api/nilai/005` | `404` |

### 4. System Testing (E2E) dengan Cypress

Pastikan `python app_login.py` sedang berjalan di **Terminal 1**, lalu di **Terminal 2**:

```bash
# Mode interaktif (Cypress App + Studio):
npx cypress open

# Mode otomatis di terminal (headless Chrome):
npx cypress run --browser chrome
```

Akun login latihan: `student01` / `123456`.

### 5. Performance & Stress Testing

```bash
python objectives/uji_beban.py
```

*(Jika `app_login.py` belum dijalankan di port 8000, skrip otomatis menjalankan server sementara di memori untuk pengujian.)*

---

## Panduan Praktik CI/CD di GitHub Actions

### Demo Merah ke Hijau (Slide 63)

1. Ubah `PESAN_PASSWORD_SALAH = "Password salah"` di `app_login.py` menjadi `"Kata sandi salah"`, lalu commit & push.
2. Buka tab **Actions** di GitHub: Job 1–3 hijau, Job 4 (`e2e`) merah, Job 5 (`deploy`) dilewati.
3. Periksa log kegagalan dan unduh artifact `screenshot-cypress`.
4. Kembalikan ke `"Password salah"`, commit & push, lalu tunggu seluruh pipeline hijau.

### Praktik Mandiri 15 Menit (Slide 65–66)

1. Push folder ini ke repository GitHub Public (atau gunakan sebagai template repository).
2. Di tab **Actions**, jalankan **Pipeline Pengujian** (`Run workflow`) dan pastikan Job 1–4 lulus (`Deploy` dilewati pada `workflow_dispatch`).
3. Tambahkan kasus `((60, 92, 36), "Lulus")` ke `unit/test_boundary.py`, lalu commit & push ke `main`.
4. Amati tab **Actions**: Job 1 (`Unit`) gagal dan Job 2–5 dilewati oleh quality gate.
5. Perbaiki rumus di `nilai.py` (misalnya `nilai_akhir = (3 * tugas + 3 * uts + 4 * uas) / 10`), commit & push ke `main`, lalu pastikan seluruh 5 job hijau termasuk `5. Deploy (simulasi)`.
