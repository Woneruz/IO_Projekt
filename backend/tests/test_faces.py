"""Testy wykrywania twarzy w pojedynczej klatce (WF-07).

Model YuNet i dwa zdjęcia z przykładów OpenCV (lena.jpg, messi5.jpg) są pobierane
przy pierwszym uruchomieniu do backend/tests/data/ (blokowane przez .gitignore).
Bez internetu testy wymagające modelu są pomijane.
"""
import urllib.request
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

from app.anonymizer.image.faces import FaceDetector, _clip, download_model

DATA = Path(__file__).parent / "data"
SAMPLES = "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/"


@pytest.fixture(scope="module")
def detector():
    try:
        download_model()
    except OSError as e:
        pytest.skip(f"nie udało się pobrać modelu: {e}")
    return FaceDetector()


def obraz(nazwa):
    """Wczytuje zdjęcie testowe, pobierając je przy pierwszym użyciu."""
    sciezka = DATA / nazwa
    if not sciezka.exists():
        DATA.mkdir(exist_ok=True)
        try:
            urllib.request.urlretrieve(SAMPLES + nazwa, sciezka)
        except OSError as e:
            pytest.skip(f"nie udało się pobrać {nazwa}: {e}")
    return cv2.imread(str(sciezka))


def test_pusta_klatka_bez_twarzy(detector):
    assert detector.detect(np.zeros((720, 1280, 3), np.uint8)) == []


def test_jedna_twarz_na_portrecie(detector):
    twarze = detector.detect(obraz("lena.jpg"))
    assert len(twarze) == 1
    t = twarze[0]
    assert t.score > 0.8
    # Twarz jest mniej więcej na środku zdjęcia 512 x 512
    assert 150 < t.x + t.w / 2 < 350 and 200 < t.y + t.h / 2 < 380


def test_mala_twarz_w_szerokim_kadrze(detector):
    twarze = detector.detect(obraz("messi5.jpg"))
    assert len(twarze) == 1
    assert twarze[0].w < 60  # twarz zajmuje mały fragment kadru


def test_rozne_rozmiary_klatek_jednym_detektorem(detector):
    portret = obraz("lena.jpg")
    assert len(detector.detect(portret)) == 1
    assert len(detector.detect(cv2.resize(portret, (1280, 1280)))) == 1
    assert len(detector.detect(portret)) == 1


def test_twarz_przy_krawedzi_przycieta_do_klatki(detector):
    # Ucinamy lewą część portretu, tak że twarz wystaje poza kadr
    przyciety = obraz("lena.jpg")[:, 260:]
    for t in detector.detect(przyciety):
        assert t.x >= 0 and t.y >= 0
        assert t.x + t.w <= przyciety.shape[1] and t.y + t.h <= przyciety.shape[0]


def test_clip_prostokata_wystajacego_poza_klatke():
    assert _clip(-10, -5, 50, 40, 100, 100) == (0, 0, 40, 35)
    assert _clip(80, 90, 50, 40, 100, 100) == (80, 90, 20, 10)
    assert _clip(10, 10, 20, 20, 100, 100) == (10, 10, 20, 20)


def test_brak_modelu_czytelny_blad(tmp_path):
    with pytest.raises(FileNotFoundError, match="Pobierz"):
        FaceDetector(tmp_path / "brak.onnx")
