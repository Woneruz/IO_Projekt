"""Testy wyciszania fragmentów nagrania (WF-13). Bez nagrań i bez Whispera.

Plik testowy tworzy ffmpeg: 3 s tonu 440 Hz, do MP4 dodatkowo szary obraz.
"""
import json
import shutil
import subprocess

import numpy as np
import pytest

from app.anonymizer.media.ffmpeg_tools import mute_segments

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="brak ffmpeg")

PROBKI_NA_S = 16000


def zrob_ton(sciezka):
    """Tworzy 3 s tonu 440 Hz (MP4 z obrazem albo samo MP3) z tytułem w metadanych."""
    obraz = []
    if sciezka.suffix == ".mp4":
        obraz = ["-f", "lavfi", "-i", "color=c=gray:s=320x240:r=25:d=3",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p"]
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
         *obraz, "-metadata", "title=Jan Kowalski", "-shortest", str(sciezka)],
        check=True, capture_output=True,
    )
    return sciezka


def probki(sciezka):
    """Dźwięk z pliku jako tablica próbek (mono, 16 kHz)."""
    wynik = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(sciezka),
         "-f", "s16le", "-ac", "1", "-ar", str(PROBKI_NA_S), "-"],
        check=True, capture_output=True,
    )
    return np.frombuffer(wynik.stdout, dtype=np.int16).astype(float)


def glosnosc(dzwiek, od_s, do_s):
    """Średnia głośność (RMS) między od_s a do_s sekundą."""
    fragment = dzwiek[int(od_s * PROBKI_NA_S):int(do_s * PROBKI_NA_S)]
    return np.sqrt(np.mean(fragment ** 2))


def ffprobe(sciezka):
    wynik = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name:format_tags",
         "-of", "json", str(sciezka)],
        check=True, capture_output=True,
    )
    return json.loads(wynik.stdout)


@pytest.mark.parametrize("rozszerzenie", [".mp4", ".mp3"])
def test_wycisza_tylko_podany_fragment(tmp_path, rozszerzenie):
    wejscie = zrob_ton(tmp_path / f"ton{rozszerzenie}")
    wynik = mute_segments(wejscie, tmp_path / f"wynik{rozszerzenie}", [(1000, 2000)])

    dzwiek = probki(wynik)
    assert glosnosc(dzwiek, 1.1, 1.9) < 50      # wyciszony fragment (1-2 s)
    assert glosnosc(dzwiek, 0.2, 0.7) > 1000    # przed nim dźwięk zostaje
    assert glosnosc(dzwiek, 2.3, 2.8) > 1000    # po nim też


def test_zapas_wokol_slowa(tmp_path):
    """Przedział jest poszerzany o margin_ms z obu stron (domyślnie 100 ms)."""
    wejscie = zrob_ton(tmp_path / "ton.mp4")
    dzwiek = probki(mute_segments(wejscie, tmp_path / "wynik.mp4", [(1000, 2000)]))
    assert glosnosc(dzwiek, 0.93, 0.98) < 50    # 50 ms przed słowem już cisza
    assert glosnosc(dzwiek, 2.02, 2.07) < 50    # i 50 ms po nim jeszcze cisza


def test_bez_fragmentow_dzwiek_bez_zmian(tmp_path):
    wejscie = zrob_ton(tmp_path / "ton.mp4")
    dzwiek = probki(mute_segments(wejscie, tmp_path / "wynik.mp4", []))
    assert glosnosc(dzwiek, 0.2, 2.8) > 1000


def test_obraz_skopiowany_metadane_usuniete(tmp_path):
    wejscie = zrob_ton(tmp_path / "ton.mp4")
    wynik = ffprobe(mute_segments(wejscie, tmp_path / "wynik.mp4", [(1000, 2000)]))

    kodeki = {s["codec_type"]: s["codec_name"] for s in wynik["streams"]}
    assert kodeki == {"video": "h264", "audio": "aac"}
    assert "title" not in wynik.get("format", {}).get("tags", {})   # NF-09
