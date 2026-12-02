import pytest
from nilai import hitung_nilai_akhir


@pytest.mark.parametrize("nilai, harapan", [
    ((59, 59, 59),  "Tidak Lulus"),
    ((60, 60, 60),  "Lulus"),
    ((61, 61, 61),  "Lulus"),
    ((-1, 60, 60),  "Error: Nilai tidak valid"),
    ((101, 60, 60), "Error: Nilai tidak valid"),
])
def test_batas(nilai, harapan):
    assert hitung_nilai_akhir(*nilai) == harapan
