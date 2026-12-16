"""Silnik anonimizacji: jeden plik przez moduł dźwięku i moduł obrazu (WF-06).

W MVP kategorie FACE i VOICE (rozdział 6.3 dokumentacji), TXT w kolejnym przyroście.
"""
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from .audio import anonymize_audio
from .image.pipeline import anonymize_video
from .media.ffmpeg_tools import mute_segments

CATEGORIES = {"FACE", "VOICE"}


@dataclass
class Result:
    faces: int                # liczba różnych twarzy (ścieżek z trackera), które zamaskowano
    frames: int               # liczba przetworzonych klatek
    removed_words: list       # wyciszone słowa z czasami (Word z modułu dźwięku), do przeglądu
    processing_time_s: float  # czas przetwarzania (do wydajności z rozdziału 7.3)

    @property
    def words_removed(self):
        """Liczba wyciszonych słów (statystyka WF-22)."""
        return len(self.removed_words)


def anonymize_file(input_path, output_path, categories):
    """Zapisuje do output_path materiał zanonimizowany w wybranych kategoriach."""
    categories = set(categories)
    if not categories or not categories <= CATEGORIES:
        raise ValueError(f"Kategorie muszą być z {sorted(CATEGORIES)}, podano: {sorted(categories)}")
    start = time.monotonic()
    input_path, output_path = Path(input_path), Path(output_path)
    faces = frames = 0
    removed_words = []

    with tempfile.TemporaryDirectory() as tmp:
        # 1. Dźwięk: przy VOICE moduł dźwięku zapisuje kopię z wyciszonymi danymi osobowymi.
        #    Obraz w tej kopii jest nietknięty (skopiowany bez kodowania).
        source = input_path
        if "VOICE" in categories:
            source = Path(tmp) / f"wyciszony{input_path.suffix}"
            removed_words = anonymize_audio(input_path, source).removed_words

        # 2. Obraz: przy FACE moduł obrazu maskuje twarze w każdej klatce pliku z punktu 1
        #    i kopiuje z niego dźwięk, więc wynik ma od razu zamaskowane twarze i wyciszone słowa.
        if "FACE" in categories and input_path.suffix.lower() != ".mp3":
            video = anonymize_video(source, output_path)
            faces, frames = video.faces, video.frames
        elif "VOICE" in categories:
            shutil.move(source, output_path)  # sam dźwięk: plik z punktu 1 jest wynikiem
        else:
            mute_segments(input_path, output_path, [])  # MP3 z samym FACE: nic do maskowania

    return Result(faces, frames, removed_words, time.monotonic() - start)
