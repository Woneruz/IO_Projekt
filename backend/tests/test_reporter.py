"""Testy rozpoznawania reportera po twarzy (WF-11).

Reporterem w testach jest osoba z lena.jpg. Inne ujęcia tej samej twarzy
(odbicie, ciemniej, rozmycie, mała twarz w dużym kadrze) mają zostać rozpoznane,
a inna osoba (messi5.jpg) nie.
"""
import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

from app.anonymizer.image.faces import FaceDetector, download_model
from app.anonymizer.image.reporter import (FaceEmbedder, ReporterProfile,
                                           download_model as download_sface)


@pytest.fixture(scope="module")
def modele():
    try:
        download_model()
        download_sface()
    except OSError as e:
        pytest.skip(f"nie udało się pobrać modeli: {e}")
    return FaceDetector(), FaceEmbedder()


@pytest.fixture(scope="module")
def profil(modele):
    from test_faces import obraz
    detektor, embedder = modele
    return ReporterProfile.from_photos([obraz("lena.jpg")], detektor, embedder)


def odcisk(modele, klatka):
    detektor, embedder = modele
    twarze = detektor.detect(klatka)
    assert len(twarze) == 1
    return embedder.embed(klatka, twarze[0])


def warianty():
    from test_faces import obraz
    lena = obraz("lena.jpg")
    w_kadrze = np.full((720, 1280, 3), 80, np.uint8)
    w_kadrze[100:356, 500:756] = cv2.resize(lena, (256, 256))
    return {
        "odbicie": cv2.flip(lena, 1),
        "ciemniej": cv2.convertScaleAbs(lena, alpha=0.6, beta=0),
        "rozmycie": cv2.GaussianBlur(lena, (9, 9), 0),
        "w_duzym_kadrze": w_kadrze,
    }


@pytest.mark.parametrize("nazwa", ["odbicie", "ciemniej", "rozmycie", "w_duzym_kadrze"])
def test_reporter_rozpoznany_w_innym_ujeciu(modele, profil, nazwa):
    assert profil.matches(odcisk(modele, warianty()[nazwa]))


def test_inna_osoba_nie_jest_reporterem(modele, profil):
    from test_faces import obraz
    e = odcisk(modele, obraz("messi5.jpg"))
    assert not profil.matches(e)
    assert profil.similarity(e) < 0.3


def test_kilka_zdjec_referencyjnych(modele):
    from test_faces import obraz
    detektor, embedder = modele
    p = ReporterProfile.from_photos([obraz("lena.jpg"), obraz("messi5.jpg")],
                                    detektor, embedder)
    assert p.embeddings.shape == (2, 128)
    assert p.matches(odcisk(modele, obraz("messi5.jpg")))


def test_zdjecie_bez_twarzy_to_blad(modele, tmp_path):
    detektor, embedder = modele
    puste = tmp_path / "puste.jpg"
    cv2.imwrite(str(puste), np.zeros((300, 300, 3), np.uint8))
    with pytest.raises(ValueError, match="puste.jpg nie znaleziono twarzy"):
        ReporterProfile.from_photos([puste], detektor, embedder)


def test_brak_zdjec_to_blad(modele):
    with pytest.raises(ValueError, match="co najmniej jedno"):
        ReporterProfile.from_photos([], *modele)


def test_wykrycie_ma_punkty_twarzy(modele):
    from test_faces import obraz
    detektor, _ = modele
    t = detektor.detect(obraz("lena.jpg"))[0]
    assert t.landmarks is not None and len(t.landmarks) == 10
