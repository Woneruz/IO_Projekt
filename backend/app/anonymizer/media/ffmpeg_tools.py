"""Operacje na plikach multimedialnych przez ffmpeg."""
import subprocess
from pathlib import Path


def _run(cmd):
    """Uruchamia ffmpeg; przy błędzie rzuca wyjątek z końcówką komunikatu ffmpeg."""
    wynik = subprocess.run(cmd, capture_output=True)
    if wynik.returncode != 0:
        blad = wynik.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"ffmpeg nie dał rady:\n{blad[-500:]}")


def extract_audio(input_path, wav_path):
    """Wyciąga ścieżkę dźwiękową do WAV 16 kHz mono (wejście dla rozpoznawania mowy)."""
    wav_path = Path(wav_path)
    _run([
        "ffmpeg",
        "-y",                  # nadpisz plik wynikowy, jeśli już istnieje
        "-i", str(input_path), # plik wejściowy
        "-vn",                 # bez obrazu
        "-ac", "1",            # 1 kanał (mono)
        "-ar", "16000",        # 16 000 próbek na sekundę
        "-c:a", "pcm_s16le",   # zwykły WAV, 16 bitów na próbkę
        str(wav_path),
    ])
    return wav_path


def mute_segments(input_path, output_path, segments_ms, margin_ms=100):
    """Zapisuje kopię materiału z wyciszonymi przedziałami (start_ms, end_ms).

    Wyciszamy oryginalną ścieżkę dźwiękową, więc jakość reszty dźwięku się nie zmienia.
    Obraz jest kopiowany bez ponownego kodowania. margin_ms poszerza każdy przedział,
    bo czasy słów z Whispera bywają przesunięte o kilkadziesiąt milisekund.
    """
    output_path = Path(output_path)
    if segments_ms:
        parts = [f"between(t,{max(0, s - margin_ms) / 1000:.3f},{(e + margin_ms) / 1000:.3f})"
                 for s, e in segments_ms]
        audio_filter = f"volume=enable='{'+'.join(parts)}':volume=0"
    else:
        audio_filter = "anull"  # filtr, który niczego nie zmienia
    audio_codec = "libmp3lame" if output_path.suffix.lower() == ".mp3" else "aac"
    _run([
        "ffmpeg", "-y", "-i", str(input_path),
        "-map", "0:v?", "-map", "0:a",  # obraz (jeśli jest) i dźwięk, bez napisów i innych ścieżek
        "-map_metadata", "-1",          # bez metadanych źródła (NF-09)
        "-c:v", "copy",                 # obraz bez zmian
        "-af", audio_filter,
        "-c:a", audio_codec, "-b:a", "192k",
        str(output_path),
    ])
    return output_path
