"""Test akceptacyjny T-08 na prawdziwym nagraniu (WF-13).

Potrzebny jest plik data/t08.mp4 w katalogu głównym repo: nagranie zdania
„Nazywam się Jan Kowalski, mieszkam przy ulicy Długiej 5”. Bez niego test jest pomijany.
"""
import re
from pathlib import Path

import pytest

from app.anonymizer.audio import anonymize_audio

NAGRANIE = Path(__file__).resolve().parents[2] / "data" / "t08.mp4"


@pytest.mark.skipif(not NAGRANIE.exists(), reason="brak nagrania testowego data/t08.mp4")
def test_t08_na_nagraniu(tmp_path):
    wynik = anonymize_audio(NAGRANIE, tmp_path / "t08_anon.mp4")
    usuniete = [re.sub(r"[^\w]", "", w.text.lower()) for w in wynik.removed_words]

    assert wynik.language == "pl"
    assert usuniete[:3] == ["jan", "kowalski", "długiej"]
    assert usuniete[3] in {"5", "pięć"}   # Whisper zapisuje numer cyfrą albo słownie
    assert wynik.words_removed == 4       # statystyka usuniętych słów z T-08
    assert (tmp_path / "t08_anon.mp4").exists()
