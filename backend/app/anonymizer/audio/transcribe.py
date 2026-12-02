"""Rozpoznawanie mowy (faster-whisper) z czasem każdego słowa (WF-12)."""
from dataclasses import dataclass
from functools import lru_cache

from faster_whisper import WhisperModel


@dataclass
class Word:
    """Jedno rozpoznane słowo, jak struktura Word w rozdziale 7.2 dokumentacji."""
    text: str      # słowo tak, jak je zapisał Whisper (może mieć przecinek, kropkę)
    start_ms: int  # początek słowa w nagraniu, w milisekundach
    end_ms: int    # koniec słowa, w milisekundach


@lru_cache(maxsize=2)
def _load_model(model_size, device):
    """Wczytuje model raz i trzyma go w pamięci (wczytanie trwa kilka sekund)."""
    compute_type = "int8" if device == "cpu" else "float16"
    return WhisperModel(model_size, device=device, compute_type=compute_type)


def transcribe(wav_path, language=None, model_size="small", device="cpu"):
    """Zwraca (lista słów, wykryty język: 'pl' albo 'en').

    language=None oznacza, że Whisper sam rozpozna język nagrania.
    """
    model = _load_model(model_size, device)
    segments, info = model.transcribe(
        str(wav_path),
        language=language,
        word_timestamps=True,  # czasy pojedynczych słów, a nie tylko całych zdań
        vad_filter=True,       # pomija ciszę, mniej "zmyślonych" słów w przerwach
    )
    words = []
    for segment in segments:   # segments to generator: rozpoznawanie dzieje się tutaj
        for w in segment.words:
            words.append(Word(
                text=w.word.strip(),
                start_ms=int(w.start * 1000),
                end_ms=int(w.end * 1000),
            ))
    return words, info.language
