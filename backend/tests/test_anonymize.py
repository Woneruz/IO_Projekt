"""Testy silnika anonimizacji i API: od wgrania pliku do pobrania wyniku (WF-06, WF-10, WF-16, T-09).

Film testowy tworzy ffmpeg ze zdjęcia lena.jpg z przykładów OpenCV (jedna twarz) i tonu 440 Hz.
Zdjęcie i model YuNet pobierają się przy pierwszym uruchomieniu, bez internetu testy są pomijane.
Tu tylko kategoria FACE: wyciszanie (VOICE) sprawdzają test_mute.py i test_audio_t08.py.
"""
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.anonymizer import routes
from app.anonymizer.image.faces import FaceDetector, download_model
from app.anonymizer.pipeline import anonymize_file
from app.main import app
from app.storage import upload

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="brak ffmpeg")

ZDJECIE = Path(__file__).parent / "data" / "lena.jpg"
ZDJECIE_URL = "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/lena.jpg"


@pytest.fixture(scope="module", autouse=True)
def model_i_zdjecie():
    try:
        download_model()
        if not ZDJECIE.exists():
            ZDJECIE.parent.mkdir(exist_ok=True)
            urllib.request.urlretrieve(ZDJECIE_URL, ZDJECIE)
    except OSError as e:
        pytest.skip(f"nie udało się pobrać modelu albo zdjęcia: {e}")


def zrob_film(sciezka, kodek="libx264", pionowy=False):
    """2 s filmu 1280x720 ze zdjęciem twarzy na środku, z tonem 440 Hz i tytułem w metadanych.

    pionowy=True: jak film z telefonu trzymanego pionowo. Klatki są zapisane poziomo
    (twarz obrócona na bok) z informacją „obróć o 90 stopni”, po obróceniu 720x1280.
    """
    filtr = "pad=1280:720:(ow-iw)/2:(oh-ih)/2,format=yuv420p"
    cel = sciezka
    if pionowy:
        filtr = "pad=720:1280:(ow-iw)/2:(oh-ih)/2,transpose=1,format=yuv420p"
        cel = sciezka.with_name("bez_obrotu" + sciezka.suffix)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(ZDJECIE),
         "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-t", "2",
         "-vf", filtr, "-r", "25",
         "-c:v", kodek, "-c:a", "aac", "-metadata", "title=Jan Kowalski", str(cel)],
        check=True, capture_output=True,
    )
    if pionowy:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-display_rotation", "90",
                        "-i", str(cel), "-c", "copy", str(sciezka)],
                       check=True, capture_output=True)
    return sciezka


def ffprobe(sciezka):
    wynik = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height:format=duration:format_tags",
         "-of", "json", str(sciezka)], check=True, capture_output=True)
    return json.loads(wynik.stdout)


def dzwiek(sciezka):
    wynik = subprocess.run(["ffmpeg", "-v", "error", "-i", str(sciezka), "-f", "s16le",
                            "-ac", "1", "-ar", "16000", "-"], check=True, capture_output=True)
    return np.frombuffer(wynik.stdout, dtype=np.int16).astype(float)


def twarze_w_filmie(sciezka):
    """Liczba wykryć twarzy we wszystkich klatkach filmu (OpenCV sam obraca filmy pionowe)."""
    detektor, film, razem = FaceDetector(), cv2.VideoCapture(str(sciezka)), 0
    while True:
        ok, klatka = film.read()
        if not ok:
            break
        razem += len(detektor.detect(klatka))
    film.release()
    return razem


def test_face_twarz_zamaskowana_reszta_jak_w_oryginale(tmp_path):
    wejscie = zrob_film(tmp_path / "film.mp4")
    assert twarze_w_filmie(wejscie) > 0          # w oryginale twarz jest widoczna

    wynik = anonymize_file(wejscie, tmp_path / "wynik.mp4", {"FACE"})

    assert wynik.faces == 1 and wynik.frames == 50 and wynik.words_removed == 0
    assert twarze_w_filmie(tmp_path / "wynik.mp4") == 0   # w wyniku detektor nie widzi twarzy
    dane = ffprobe(tmp_path / "wynik.mp4")
    obraz = next(s for s in dane["streams"] if s["codec_type"] == "video")
    assert (obraz["codec_name"], obraz["width"], obraz["height"]) == ("h264", 1280, 720)
    assert abs(float(dane["format"]["duration"]) - 2) < 0.2
    assert "title" not in dane["format"].get("tags", {})  # NF-09
    # T-09: przy samym FACE dźwięk jest skopiowany bez zmian
    przed, po = dzwiek(wejscie), dzwiek(tmp_path / "wynik.mp4")
    assert np.array_equal(przed[:len(po)], po[:len(przed)])


def test_h265_zostaje_h265(tmp_path):
    wejscie = zrob_film(tmp_path / "film.mp4", kodek="libx265")
    anonymize_file(wejscie, tmp_path / "wynik.mp4", {"FACE"})
    obraz = next(s for s in ffprobe(tmp_path / "wynik.mp4")["streams"] if s["codec_type"] == "video")
    assert obraz["codec_name"] == "hevc"


def test_film_pionowy_z_telefonu(tmp_path):
    wejscie = zrob_film(tmp_path / "film.mp4", pionowy=True)
    assert twarze_w_filmie(wejscie) > 0               # po obróceniu twarz stoi prosto
    wynik = anonymize_file(wejscie, tmp_path / "wynik.mp4", {"FACE"})
    assert wynik.faces >= 1
    assert twarze_w_filmie(tmp_path / "wynik.mp4") == 0
    obraz = next(s for s in ffprobe(tmp_path / "wynik.mp4")["streams"] if s["codec_type"] == "video")
    assert (obraz["width"], obraz["height"]) == (720, 1280)   # wynik też pionowy


@pytest.mark.parametrize("kategorie", [set(), {"TXT"}, {"FACE", "TXT"}])
def test_niedozwolone_kategorie(tmp_path, kategorie):
    with pytest.raises(ValueError):
        anonymize_file(tmp_path / "film.mp4", tmp_path / "wynik.mp4", kategorie)


# ---------- API: wgranie, anonimizacja, pobranie ----------

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(upload, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(routes, "RESULT_DIR", tmp_path / "results")
    return TestClient(app)


def test_api_wgranie_anonimizacja_pobranie(tmp_path, client):
    film = zrob_film(tmp_path / "film.mp4")
    with open(film, "rb") as f:
        material_id = client.post("/api/materials", files={"file": ("film.mp4", f)}).json()["id"]

    odp = client.post(f"/api/materials/{material_id}/anonymize", params={"categories": ["FACE"]})
    assert odp.status_code == 200
    assert odp.json()["status"] == "review" and odp.json()["faces"] == 1

    odp = client.get(f"/api/materials/{material_id}/result")
    assert odp.status_code == 200
    (tmp_path / "pobrany.mp4").write_bytes(odp.content)
    assert twarze_w_filmie(tmp_path / "pobrany.mp4") == 0


def test_api_bledy(client):
    nieznany = "00000000-0000-0000-0000-000000000000"
    assert client.post(f"/api/materials/{nieznany}/anonymize",
                       params={"categories": ["FACE"]}).status_code == 404
    assert client.get(f"/api/materials/{nieznany}/result").status_code == 404
    assert client.post(f"/api/materials/{nieznany}/anonymize",
                       params={"categories": ["TXT"]}).status_code == 422
    assert client.get("/api/materials/*/result").status_code == 422   # tylko identyfikator UUID
