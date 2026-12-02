import pytest
from nilai import hitung_nilai_akhir

KASUS = [
    ("WB-01", (80, 70, 90),     "Lulus"),
    ("WB-02", (50, 50, 50),     "Tidak Lulus"),
    ("WB-03", (-5, 70, 80),     "Error: Nilai tidak valid"),
    ("WB-04", (70, 120, 80),    "Error: Nilai tidak valid"),
    ("WB-05", (0, 0, 0),        "Tidak Lulus"),
    ("WB-06", (100, 100, 100),  "Lulus"),
]


@pytest.mark.parametrize(
    "nilai, harapan",
    [k[1:] for k in KASUS],
    ids=[k[0] for k in KASUS],
)
def test_nilai_akhir(nilai, harapan):
    assert hitung_nilai_akhir(*nilai) == harapan
