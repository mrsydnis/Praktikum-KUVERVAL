def hitung_nilai_akhir(tugas, uts, uas):
    if not (0 <= tugas <= 100 and 0 <= uts <= 100 and 0 <= uas <= 100):
        return "Error: Nilai tidak valid"

    nilai_akhir = (0.3 * tugas) + (0.3 * uts) + (0.4 * uas)

    if nilai_akhir >= 60:
        return "Lulus"
    else:
        return "Tidak Lulus"
