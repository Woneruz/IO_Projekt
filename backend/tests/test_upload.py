"""Testy wgrywania pliku przez API (WF-04, WF-05).

Pliki tworzy ffmpeg, jak w test_t02.py. Folder na wgrane pliki jest tymczasowy.
"""
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage import upload

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="brak ffmpeg")

client = TestClient(app)


@pytest.fixture(autouse=True)
def folder_tymczasowy(tmp_path, monkeypatch):
    """Każdy test zapisuje pliki do własnego folderu, a nie do data/uploads."""
    monkeypatch.setattr(upload, "UPLOAD_DIR", tmp_path / "uploads")
    return tmp_path / "uploads"


def zrob_plik(sciezka, rozdzielczosc="1280x720", kodek="libx264"):
    """Tworzy 2 s wideo z czarnym obrazem."""
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={rozdzielczosc}:r=5",
         "-t", "2", "-c:v", kodek, str(sciezka)],
        check=True, capture_output=True,
    )
    return sciezka


def wgraj(sciezka, nazwa=None):
    with open(sciezka, "rb") as f:
        return client.post("/api/materials", files={"file": (nazwa or sciezka.name, f)})


def test_poprawny_plik_przyjety(tmp_path, folder_tymczasowy):
    odp = wgraj(zrob_plik(tmp_path / "film.mp4"))

    assert odp.status_code == 201
    dane = odp.json()
    assert dane["container"] == "MP4" and dane["codec"] == "H264"
    assert (dane["width"], dane["height"], dane["duration_s"]) == (1280, 720, 2)
    assert dane["status"] == "uploaded"
    assert (folder_tymczasowy / f"{dane['id']}.mp4").exists()


def test_avi_odrzucony_i_usuniety(tmp_path, folder_tymczasowy):
    odp = wgraj(zrob_plik(tmp_path / "film.avi", kodek="mpeg4"))

    assert odp.status_code == 400
    assert "Nieobsługiwany format" in odp.json()["detail"]
    assert list(folder_tymczasowy.iterdir()) == []   # odrzucony plik nie zostaje na dysku


def test_480p_odrzucony(tmp_path):
    odp = wgraj(zrob_plik(tmp_path / "film.mp4", rozdzielczosc="854x480"))
    assert odp.status_code == 400
    assert "za mała" in odp.json()["detail"]


def test_uszkodzony_plik_odrzucony(tmp_path):
    zly = tmp_path / "zly.mp4"
    zly.write_bytes(b"to nie jest film" * 100)
    odp = wgraj(zly)
    assert odp.status_code == 400
    assert "uszkodzony" in odp.json()["detail"]


def test_nazwa_pliku_nie_wychodzi_poza_folder(tmp_path, folder_tymczasowy):
    odp = wgraj(zrob_plik(tmp_path / "film.mp4"), nazwa="../../film.mp4")

    assert odp.status_code == 201
    # jedyny zapisany plik leży w folderze i ma nazwę z identyfikatora
    assert [p.name for p in folder_tymczasowy.iterdir()] == [f"{odp.json()['id']}.mp4"]


def test_brak_pliku(tmp_path):
    assert client.post("/api/materials").status_code == 422
