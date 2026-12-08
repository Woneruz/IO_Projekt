"""Walidacja wgrywanych plików (WF-04, WF-05)."""
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

# Dozwolone rozszerzenia i nazwa kontenera, którą ffprobe podaje dla każdego z nich
ALLOWED_CONTAINERS = {".mp4": "mp4", ".mov": "mov", ".mp3": "mp3"}
# Dozwolone kodeki obrazu: nazwa w ffprobe -> nazwa dla człowieka
VIDEO_CODECS = {"h264": "H.264", "hevc": "H.265"}
# Maksymalna długość materiału (WF-05)
MAX_DURATION_S = 30 * 60
# Zapas: kontener zapisuje długość z zaokrągleniem, więc 30:00 bywa zapisane jako 1800,02 s
DURATION_TOLERANCE_S = 1
# Rozdzielczość (WF-05): od 720p (1280×720) do 4K (3840×2160).
# Film pionowy z telefonu (np. 1080×1920) to ta sama rozdzielczość, tylko obrócona,
# dlatego porównujemy krótszy i dłuższy bok, a nie szerokość i wysokość.
MIN_SHORT_SIDE = 720
MAX_SHORT_SIDE, MAX_LONG_SIDE = 2160, 3840


class InvalidMediaError(Exception):
    """Plik nie spełnia WF-04 lub WF-05. Treść wyjątku to przyczyna odrzucenia."""


@dataclass
class MediaInfo:
    """To, co ffprobe mówi o pliku (tylko pola potrzebne do walidacji)."""
    container: str           # kontener, np. "mov,mp4,m4a,3gp,3g2,mj2" albo "avi"
    duration_s: float        # długość w sekundach
    video_codec: str | None  # np. "h264", "hevc" (H.265); None, gdy brak obrazu
    width: int | None
    height: int | None
    audio_codec: str | None  # np. "aac", "mp3"; None, gdy brak dźwięku


def probe(path):
    """Odczytuje plik przez ffprobe i zwraca MediaInfo."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries",
        "format=format_name,duration:stream=codec_type,codec_name,width,height"
        ":stream_disposition=attached_pic",
        "-of", "json",
        str(path),
    ]
    wynik = subprocess.run(cmd, capture_output=True)
    if wynik.returncode != 0:
        raise InvalidMediaError("Plik jest uszkodzony albo nie jest plikiem wideo ani audio.")
    dane = json.loads(wynik.stdout)

    video = audio = None
    for s in dane.get("streams", []):
        # okładka w MP3 to dla ffprobe "obraz" (attached_pic), a nie prawdziwe wideo
        if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic"):
            video = video or s
        elif s.get("codec_type") == "audio":
            audio = audio or s

    return MediaInfo(
        container=dane["format"]["format_name"],
        duration_s=float(dane["format"].get("duration", 0)),
        video_codec=video["codec_name"] if video else None,
        width=video.get("width") if video else None,
        height=video.get("height") if video else None,
        audio_codec=audio["codec_name"] if audio else None,
    )


def check_rules(info, extension):
    """Zwraca listę przyczyn odrzucenia. Pusta lista oznacza, że plik jest poprawny."""
    ext = extension.lower()
    if ext not in ALLOWED_CONTAINERS:
        return [f"Nieobsługiwany format pliku ({ext or 'brak rozszerzenia'}). "
                "Dozwolone: MP4, MOV, MP3."]

    reasons = []
    # ffprobe podaje kontener jako listę nazw po przecinku, np. "mov,mp4,m4a,3gp,3g2,mj2"
    if ALLOWED_CONTAINERS[ext] not in info.container.split(","):
        reasons.append(f"Zawartość pliku nie pasuje do rozszerzenia {ext} "
                       f"(w środku jest: {info.container}).")
    if info.duration_s > MAX_DURATION_S + DURATION_TOLERANCE_S:
        minuty, sekundy = divmod(round(info.duration_s), 60)
        reasons.append(f"Materiał trwa {minuty} min {sekundy} s, a może trwać najwyżej 30 min.")
    if ext == ".mp3":
        if info.audio_codec != "mp3":
            reasons.append("Plik MP3 nie zawiera dźwięku w formacie MP3.")
    elif info.video_codec is None:
        reasons.append("Plik wideo nie zawiera obrazu.")
    elif info.video_codec not in VIDEO_CODECS:
        reasons.append(f"Kodek obrazu {info.video_codec} nie jest obsługiwany. "
                       "Dozwolone: H.264, H.265.")
    if ext != ".mp3" and info.width and info.height:
        krotszy, dluzszy = sorted((info.width, info.height))
        if krotszy < MIN_SHORT_SIDE:
            reasons.append(f"Rozdzielczość {info.width}×{info.height} jest za mała. "
                           "Minimum to 720p (1280×720).")
        elif krotszy > MAX_SHORT_SIDE or dluzszy > MAX_LONG_SIDE:
            reasons.append(f"Rozdzielczość {info.width}×{info.height} jest za duża. "
                           "Maksimum to 4K (3840×2160).")
    return reasons


def validate_media(path):
    """Sprawdza plik. Przy błędzie rzuca InvalidMediaError z przyczyną, inaczej zwraca MediaInfo."""
    info = probe(path)
    reasons = check_rules(info, Path(path).suffix)
    if reasons:
        raise InvalidMediaError(" ".join(reasons))
    return info
