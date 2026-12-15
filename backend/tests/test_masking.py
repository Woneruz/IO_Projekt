"""Testy maskowania twarzy w klatce (WF-10)."""
import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

from app.anonymizer.image.faces import Detection
from app.anonymizer.image.masking import expand_box, mask_faces


def losowa_klatka(w=640, h=480, ziarno=0):
    return np.random.default_rng(ziarno).integers(0, 256, (h, w, 3), dtype=np.uint8)


def twarz(x, y, w, h):
    return Detection(x, y, w, h, 0.9)


def test_expand_box_powieksza_i_przycina():
    assert expand_box(100, 100, 100, 100, 0.1, 640, 480) == (90, 90, 120, 120)
    assert expand_box(0, 0, 100, 100, 0.2, 640, 480) == (0, 0, 120, 120)
    assert expand_box(600, 440, 40, 40, 0.0, 640, 480) == (600, 440, 40, 40)


def test_fill_jednolity_kolor_reszta_bez_zmian():
    oryginal = losowa_klatka()
    klatka = mask_faces(oryginal.copy(), [twarz(100, 100, 80, 80)], method="fill",
                        margin=0.0, color=(0, 0, 255))
    assert (klatka[100:180, 100:180] == (0, 0, 255)).all()
    poza = np.ones(klatka.shape[:2], bool)
    poza[100:180, 100:180] = False
    assert (klatka[poza] == oryginal[poza]).all()


def test_pikselizacja_grube_bloki():
    klatka = mask_faces(losowa_klatka(), [twarz(200, 100, 160, 160)], margin=0.0,
                        blocks=8)
    fragment = klatka[100:260, 200:360]
    # Każdy blok 20 x 20 jest jednolity, więc różnych kolorów jest najwyżej 8 x 8
    assert len(np.unique(fragment.reshape(-1, 3), axis=0)) <= 64
    assert (fragment[0:20, 0:20] == fragment[0, 0]).all()


def test_margines_zakrywa_brzegi_twarzy():
    klatka = mask_faces(losowa_klatka(), [twarz(200, 200, 100, 100)], method="fill",
                        margin=0.15)
    assert (klatka[185:315, 185:315] == 0).all()


def test_twarz_przy_krawedzi_i_pusty_prostokat():
    klatka = losowa_klatka()
    mask_faces(klatka, [twarz(600, 440, 40, 40), twarz(10, 10, 0, 0)], method="fill")
    assert (klatka[440:480, 600:640] == 0).all()


def test_dziala_z_wynikiem_trackera():
    from app.anonymizer.image.tracking import FaceTracker
    tr = FaceTracker()
    sciezki = tr.update([twarz(50, 50, 60, 60)], frame_size=(640, 480))
    klatka = mask_faces(losowa_klatka(), sciezki, method="fill", margin=0.0)
    assert (klatka[50:110, 50:110] == 0).all()


def test_nieznana_metoda():
    with pytest.raises(ValueError, match="Nieznana metoda"):
        mask_faces(losowa_klatka(), [], method="blur")


@pytest.mark.parametrize("metoda", ["pixelate", "fill"])
def test_po_zamaskowaniu_detektor_nie_widzi_twarzy(metoda):
    """Sprawdzian skuteczności: zamaskowana twarz nie jest już twarzą dla detektora."""
    from test_faces import obraz
    from app.anonymizer.image.faces import FaceDetector, download_model
    try:
        download_model()
    except OSError as e:
        pytest.skip(f"nie udało się pobrać modelu: {e}")
    detektor = FaceDetector()
    portret = obraz("lena.jpg")
    twarze = detektor.detect(portret)
    assert len(twarze) == 1
    mask_faces(portret, twarze, method=metoda)
    assert detektor.detect(portret) == []
