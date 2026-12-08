"""Test T-02 z dokumentacji (WF-04, WF-05) na prawdziwych plikach.

Pliki tworzy ffmpeg z czarnego obrazu w 1 klatce na sekundę, bez dźwięku.
Dzięki temu nawet 30 min w 4K powstaje szybko i zajmuje mało miejsca.
"""
import shutil
import subprocess

import pytest

from app.storage.validation import InvalidMediaError, validate_media

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="brak ffmpeg")


def zrob_plik(sciezka, rozdzielczosc, dlugosc_s, kodek):
    """Tworzy plik wideo z czarnym obrazem o podanej rozdzielczości, długości i kodeku."""
    szybko = ["-preset", "ultrafast"] if kodek in ("libx264", "libx265") else []
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", f"color=c=black:s={rozdzielczosc}:r=1",
         "-t", str(dlugosc_s), "-c:v", kodek, *szybko, str(sciezka)],
        check=True, capture_output=True,
    )
    return sciezka


@pytest.fixture(scope="module")
def pliki(tmp_path_factory):
    """Cztery pliki z T-02. Tworzone raz na cały moduł, w katalogu tymczasowym."""
    d = tmp_path_factory.mktemp("t02")
    return {
        "4k_30min": zrob_plik(d / "4k_30min.mp4", "3840x2160", 30 * 60, "libx265"),
        "avi": zrob_plik(d / "film.avi", "1280x720", 2, "mpeg4"),
        "31min": zrob_plik(d / "31min.mp4", "1280x720", 31 * 60, "libx264"),
        "480p": zrob_plik(d / "480p.mp4", "854x480", 2, "libx264"),
    }


def test_t02_mp4_h265_4k_30_min_przyjety(pliki):
    info = validate_media(pliki["4k_30min"])
    assert (info.video_codec, info.width, info.height) == ("hevc", 3840, 2160)


def test_t02_avi_odrzucony(pliki):
    with pytest.raises(InvalidMediaError, match="Nieobsługiwany format"):
        validate_media(pliki["avi"])


def test_t02_31_minut_odrzucony(pliki):
    with pytest.raises(InvalidMediaError, match="31 min"):
        validate_media(pliki["31min"])


def test_t02_480p_odrzucony(pliki):
    with pytest.raises(InvalidMediaError, match="za mała"):
        validate_media(pliki["480p"])
