"""Testy śledzenia twarzy między klatkami (WF-09, T-06).

Większość testów podaje trackerowi gotowe wykrycia, więc nie potrzebuje modelu.
Ostatni test sprawdza całość z prawdziwym detektorem na sztucznym filmie.
"""
import numpy as np
import pytest

from app.anonymizer.image.faces import Detection
from app.anonymizer.image.tracking import FaceTracker, iou


def det(x, y, w=50, h=60):
    return Detection(x, y, w, h, 0.9)


def test_iou():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (20, 20, 10, 10)) == 0.0
    assert iou((0, 0, 10, 10), (5, 0, 10, 10)) == pytest.approx(50 / 150)


def test_ta_sama_twarz_ma_staly_numer():
    tr = FaceTracker()
    numery = {tr.update([det(100 + 3 * i, 100)])[0].track_id for i in range(30)}
    assert numery == {1}


def test_dwie_twarze_dwa_numery_mimo_ruchu():
    tr = FaceTracker()
    for i in range(20):
        # Lewa idzie w prawo, prawa w lewo, ale się nie spotykają
        wynik = tr.update([det(100 + 4 * i, 100), det(600 - 4 * i, 100)])
        assert sorted(t.track_id for t in wynik) == [1, 2]
    po_x = {t.track_id: t.x for t in wynik}
    assert po_x[1] < po_x[2]


def test_maska_trwa_gdy_detektor_zgubi_twarz():
    tr = FaceTracker(max_missed=10)
    for i in range(10):
        tr.update([det(100 + 5 * i, 100)])  # twarz jedzie w prawo 5 px na klatkę
    ostatnie_x = 100 + 5 * 9
    for k in range(1, 6):  # 5 klatek bez wykrycia
        wynik = tr.update([])
        assert len(wynik) == 1
        t = wynik[0]
        assert t.predicted and t.track_id == 1
        # Prostokąt jedzie dalej z ostatnią prędkością
        assert t.x == pytest.approx(ostatnie_x + 5 * k, abs=2)


def test_sciezka_znika_po_max_missed():
    tr = FaceTracker(max_missed=3)
    tr.update([det(100, 100)])
    for _ in range(3):
        assert len(tr.update([])) == 1
    assert tr.update([]) == []


def test_powrot_twarzy_po_przerwie_ten_sam_numer():
    tr = FaceTracker(max_missed=10)
    for i in range(5):
        tr.update([det(100 + 2 * i, 100)])
    for _ in range(4):
        tr.update([])
    wynik = tr.update([det(100 + 2 * 9, 100)])
    assert [(t.track_id, t.predicted) for t in wynik] == [(1, False)]


def test_nowa_osoba_dostaje_nowy_numer_numery_sie_nie_powtarzaja():
    tr = FaceTracker(max_missed=1)
    assert tr.update([det(100, 100)])[0].track_id == 1
    tr.update([]); tr.update([])  # ścieżka 1 wygasa
    assert tr.update([det(100, 100)])[0].track_id == 2
    wynik = tr.update([det(100, 100), det(500, 300)])
    assert sorted(t.track_id for t in wynik) == [2, 3]


def test_przewidziany_prostokat_przyciety_do_klatki():
    tr = FaceTracker(max_missed=20)
    for i in range(5):
        tr.update([det(560 + 10 * i, 100)], frame_size=(640, 480))
    for _ in range(10):
        for t in tr.update([], frame_size=(640, 480)):
            assert t.x >= 0 and t.x + t.w <= 640
    # Po wyjeździe całkiem poza kadr nic nie zwracamy
    assert tr.update([], frame_size=(640, 480)) == []


def test_t06_maska_ciagla_na_filmie(tmp_path):
    """Twarz przesuwa się przez kadr, a w części klatek jest zasłonięta (jak przy
    odwróceniu głowy). Maska ma być obecna w każdej klatce, z jednym numerem."""
    cv2 = pytest.importorskip("cv2")
    from test_faces import obraz
    from app.anonymizer.image.faces import FaceDetector, download_model
    try:
        download_model()
    except OSError as e:
        pytest.skip(f"nie udało się pobrać modelu: {e}")
    detektor = FaceDetector()
    twarz = cv2.resize(obraz("lena.jpg"), (256, 256))

    tr = FaceTracker(max_missed=15)
    zasloniete = set(range(12, 20))  # 8 klatek, w których detektor nic nie widzi
    numery = set()
    for i in range(40):
        klatka = np.full((480, 960, 3), 40, np.uint8)
        x = 20 + 15 * i
        klatka[100:356, x:x + 256] = twarz
        if i in zasloniete:
            klatka[100:356, x:x + 256] = 40  # twarz "znika" dla detektora
        wynik = tr.update(detektor.detect(klatka), frame_size=(960, 480))
        assert len(wynik) == 1, f"klatka {i}: brak maski"
        t = wynik[0]
        numery.add(t.track_id)
        # Maska pokrywa się z prawdziwym położeniem twarzy także w klatkach zasłoniętych
        srodek_x = x + 128
        assert t.x < srodek_x < t.x + t.w, f"klatka {i}: maska obok twarzy"
    assert numery == {1}
