import sqlite3
import threading
from nilai import hitung_nilai_akhir


class RepoNilai:
    """Repository nilai berbasis SQLite (default: di memori agar selalu bersih)."""

    def __init__(self, db_path=":memory:"):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS nilai (
                    nim TEXT PRIMARY KEY,
                    status TEXT NOT NULL
                )
                """
            )
            self._conn.commit()

    def simpan(self, nim, status):
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO nilai (nim, status) VALUES (?, ?)",
                (str(nim), status),
            )
            self._conn.commit()

    def ambil(self, nim):
        with self._lock:
            row = self._conn.execute(
                "SELECT status FROM nilai WHERE nim = ?",
                (str(nim),),
            ).fetchone()
            return row[0] if row else None

    def tutup(self):
        with self._lock:
            self._conn.close()


class ServiceNilai:
    """Layanan untuk menghitung status nilai akhir dan menyimpannya jika valid."""

    def __init__(self, repo, hitung=hitung_nilai_akhir):
        self.repo = repo
        self.hitung = hitung

    def proses(self, nim, tugas, uts, uas):
        status = self.hitung(tugas, uts, uas)
        if not status.startswith("Error:"):
            self.repo.simpan(nim, status)
        return status
