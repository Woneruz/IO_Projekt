"""Operacje na plikach multimedialnych przez ffmpeg."""
import subprocess
from pathlib import Path


def extract_audio(input_path, wav_path):
    """Wyciąga ścieżkę dźwiękową do WAV 16 kHz mono (wejście dla rozpoznawania mowy)."""
    wav_path = Path(wav_path)
    cmd = [
        "ffmpeg",
        "-y",                  # nadpisz plik wynikowy, jeśli już istnieje
        "-i", str(input_path), # plik wejściowy
        "-vn",                 # bez obrazu
        "-ac", "1",            # 1 kanał (mono)
        "-ar", "16000",        # 16 000 próbek na sekundę
        "-c:a", "pcm_s16le",   # zwykły WAV, 16 bitów na próbkę
        str(wav_path),
    ]
    wynik = subprocess.run(cmd, capture_output=True)
    if wynik.returncode != 0:
        blad = wynik.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"ffmpeg nie dał rady:\n{blad[-500:]}")
    return wav_path
