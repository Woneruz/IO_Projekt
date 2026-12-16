"""Testy anonimizacji całego filmu w module obrazu (WF-07, WF-09, WF-10, WF-16).

Film testowy powstaje w teście: zdjęcie twarzy (lena.jpg) przesuwa się po szarym
tle, a ffmpeg dokłada ton 440 Hz jako dźwięk.
"""
import json
import shutil
import subprocess

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="brak ffmpeg")

from app.anonymizer.image.faces import FaceDetector, download_model
from app.anonymizer.image.pipeline import anonymize_video

W, H, FPS, KLATKI = 640, 360, 10, 30


@pytest.fixture(scope="module")
def detector():
    try:
        download_model()
    except OSError as e:
        pytest.skip(f"nie udało się pobrać modelu: {e}")
    return FaceDetector()


def zrob_film(sciezka, kodek="libx264", dzwiek=True):
    """Film W x H, KLATKI klatek, z twarzą jadącą w prawo; opcjonalnie z dźwiękiem."""
    from test_faces import obraz
    twarz = cv2.resize(obraz("lena.jpg"), (160, 160))
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if dzwiek:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={KLATKI / FPS}",
                "-c:a", "aac"]
    cmd += ["-c:v", kodek, "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(sciezka)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(KLATKI):
        klatka = np.full((H, W, 3), 90, np.uint8)
        x = 20 + 12 * i
        klatka[100:260, x:x + 160] = twarz
        ff.stdin.write(klatka.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0
    return sciezka


def strumienie(sciezka):
    wynik = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,nb_frames", "-of", "json", str(sciezka)],
        capture_output=True, check=True)
    return {s["codec_type"]: s for s in json.loads(wynik.stdout)["streams"]}


def test_twarze_zamaskowane_w_kazdej_klatce(tmp_path, detector):
    wejscie = zrob_film(tmp_path / "wejscie.mp4")
    wynik = anonymize_video(wejscie, tmp_path / "wynik.mp4", detector=detector)
    assert wynik.frames == KLATKI
    assert wynik.frames_with_faces == KLATKI
    assert wynik.faces == 1

    cap = cv2.VideoCapture(str(tmp_path / "wynik.mp4"))
    sprawdzone = 0
    while True:
        ok, klatka = cap.read()
        if not ok:
            break
        assert detector.detect(klatka) == [], f"twarz widoczna w klatce {sprawdzone}"
        sprawdzone += 1
    assert sprawdzone == KLATKI


def test_dzwiek_kodek_i_rozdzielczosc_jak_w_oryginale(tmp_path, detector):
    wejscie = zrob_film(tmp_path / "wejscie.mp4")
    anonymize_video(wejscie, tmp_path / "wynik.mp4", method="fill", detector=detector)
    przed, po = strumienie(wejscie), strumienie(tmp_path / "wynik.mp4")
    assert po["video"]["codec_name"] == "h264"
    assert (po["video"]["width"], po["video"]["height"]) == (W, H)
    assert po["audio"]["codec_name"] == przed["audio"]["codec_name"] == "aac"


def test_h265_zostaje_h265(tmp_path, detector):
    wejscie = zrob_film(tmp_path / "wejscie.mov", kodek="libx265")
    anonymize_video(wejscie, tmp_path / "wynik.mov", detector=detector)
    assert strumienie(tmp_path / "wynik.mov")["video"]["codec_name"] == "hevc"


def test_film_bez_dzwieku(tmp_path, detector):
    wejscie = zrob_film(tmp_path / "wejscie.mp4", dzwiek=False)
    anonymize_video(wejscie, tmp_path / "wynik.mp4", detector=detector)
    assert "audio" not in strumienie(tmp_path / "wynik.mp4")


def test_postep_rosnie_do_1(tmp_path, detector):
    wejscie = zrob_film(tmp_path / "wejscie.mp4")
    postep = []
    anonymize_video(wejscie, tmp_path / "wynik.mp4", detector=detector,
                    progress=postep.append)
    assert postep == sorted(postep)
    assert postep[-1] == 1.0


def test_plik_bez_obrazu(tmp_path, detector):
    mp3 = tmp_path / "glos.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    "sine=duration=1", str(mp3)], check=True)
    with pytest.raises(ValueError, match="nie zawiera obrazu"):
        anonymize_video(mp3, tmp_path / "wynik.mp3", detector=detector)
