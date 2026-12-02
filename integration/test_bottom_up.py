from layanan import RepoNilai, ServiceNilai


def test_1_repo_dengan_database():
    repo = RepoNilai()
    repo.simpan("001", "Lulus")
    assert repo.ambil("001") == "Lulus"


def test_2_layanan_hitung_dan_database():
    repo = RepoNilai()                       # modul asli, tanpa stub
    ServiceNilai(repo).proses("002", 50, 50, 50)
    assert repo.ambil("002") == "Tidak Lulus"
