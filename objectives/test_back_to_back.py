import pytest
from nilai import hitung_nilai_akhir


def _versi_referensi(tugas, uts, uas):
    if not (0 <= tugas <= 100 and 0 <= uts <= 100 and 0 <= uas <= 100):
        return "Error: Nilai tidak valid"
    total = (3 * tugas + 3 * uts + 4 * uas) / 10
    return "Lulus" if total >= 60 else "Tidak Lulus"


@pytest.mark.parametrize("masukan", [
    (80, 70, 90),
    (50, 50, 50),
    (60, 60, 60),
    (0, 0, 0),
    (100, 100, 100),
    (-1, 50, 50),
    (50, 101, 50),
])
def test_back_to_back_keluaran_konsisten(masukan):
    assert hitung_nilai_akhir(*masukan) == _versi_referensi(*masukan)
