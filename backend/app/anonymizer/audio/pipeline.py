"""Moduł dźwięku: rozpoznanie mowy, wykrycie danych osobowych, wyciszenie (WF-12, WF-13)."""
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ..media.ffmpeg_tools import extract_audio, mute_segments
from .pii import find_personal_data
from .transcribe import Word, transcribe


@dataclass
class AudioResult:
    language: str              # wykryty język nagrania: 'pl' albo 'en'
    words: list[Word]          # cała transkrypcja z czasami słów
    removed_words: list[Word]  # słowa wyciszone jako dane osobowe

    @property
    def words_removed(self):
        """Statystyka „liczba usuniętych słów” (WF-22, pole words_removed w Statistics)."""
        return len(self.removed_words)


def anonymize_audio(input_path, output_path, language=None, model_size="small", device="cpu"):
    """Zapisuje do output_path materiał z wyciszonymi wypowiadanymi danymi osobowymi."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = extract_audio(input_path, Path(tmp) / "audio.wav")
        words, detected = transcribe(wav, language, model_size, device)
    removed = find_personal_data(words, detected)
    mute_segments(input_path, output_path, [(w.start_ms, w.end_ms) for w in removed])
    return AudioResult(language=detected, words=words, removed_words=removed)
