"""Moduł obrazu dla całego filmu: wykrycie, śledzenie i maskowanie twarzy w każdej
klatce, zapis z oryginalnym dźwiękiem (WF-07, WF-09, WF-10, WF-16).

Klatki czyta OpenCV, a zamaskowane klatki trafiają prosto do ffmpeg przez potok
(bez pliku pośredniego). Dźwięk jest kopiowany z oryginału bez ponownego kodowania.
Wynik ma ten sam kodek obrazu co źródło (H.264 albo H.265).
"""
import json
import subprocess
import tempfile
import time
from dataclasses import dataclass

import cv2

from .faces import FaceDetector
from .masking import mask_faces
from .tracking import FaceTracker

# Kodek źródła (nazwa w ffprobe) -> koder ffmpeg dla wyniku
ENCODERS = {"h264": "libx264", "hevc": "libx265"}
# Jak długo maska trzyma zgubioną twarz, niezależnie od liczby klatek na sekundę
HOLD_S = 0.5


@dataclass
class VideoResult:
    frames: int               # liczba przetworzonych klatek
    frames_with_faces: int    # klatki, w których coś zamaskowano
    faces: int                # liczba różnych twarzy (ścieżek)
    processing_time_s: float  # czas przetwarzania, do wydajności (WF-22)


def _video_stream(path):
    """Kodek i liczba klatek na sekundę (jako ułamek, np. "30000/1001") z ffprobe."""
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0",
           "-show_entries", "stream=codec_name,avg_frame_rate", "-of", "json", str(path)]
    wynik = subprocess.run(cmd, capture_output=True, check=True)
    streams = json.loads(wynik.stdout).get("streams", [])
    if not streams:
        raise ValueError(f"{path} nie zawiera obrazu.")
    return streams[0]["codec_name"], streams[0]["avg_frame_rate"]


def anonymize_video(input_path, output_path, method="pixelate", progress=None,
                    detector=None):
    """Zapisuje do output_path film z zamaskowanymi twarzami i oryginalnym dźwiękiem.

    progress: opcjonalna funkcja wywoływana z ułamkiem 0..1 (postęp, WF-24).
    detector: gotowy FaceDetector, żeby nie wczytywać modelu przy każdym filmie.
    """
    codec, fps_txt = _video_stream(input_path)
    cap = cv2.VideoCapture(str(input_path))
    if not cap.isOpened():
        raise ValueError(f"Nie da się otworzyć {input_path}.")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0

    detector = detector or FaceDetector()
    tracker = FaceTracker(max_missed=max(1, round(HOLD_S * fps)))
    frames = with_faces = 0
    track_ids = set()
    start = time.perf_counter()

    ok, frame = cap.read()
    if not ok:
        raise ValueError(f"{input_path} nie zawiera żadnej klatki.")
    # Rozmiar bierzemy z klatki: OpenCV obraca filmy pionowe z telefonu
    h, w = frame.shape[:2]
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", fps_txt,
        "-i", "-",                          # 0: zamaskowane klatki z potoku
        "-i", str(input_path),              # 1: oryginał, tylko dla dźwięku
        "-map", "0:v", "-map", "1:a?",      # "?" = film bez dźwięku też jest poprawny
        "-c:v", ENCODERS.get(codec, "libx264"), "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(output_path),
    ]
    with tempfile.TemporaryFile() as log:
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log)
        try:
            while ok:
                faces = tracker.update(detector.detect(frame), frame_size=(w, h))
                mask_faces(frame, faces, method=method)
                ff.stdin.write(frame.tobytes())
                frames += 1
                if faces:
                    with_faces += 1
                    track_ids.update(f.track_id for f in faces)
                if progress and total:
                    progress(min(frames / total, 1.0))
                ok, frame = cap.read()
        except BrokenPipeError:
            pass  # ffmpeg się zakończył; błąd zgłaszamy niżej, z jego komunikatem
        finally:
            cap.release()
            try:
                ff.stdin.close()
            except BrokenPipeError:
                pass
            ff.wait()
        if ff.returncode != 0:
            log.seek(0)
            blad = log.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"ffmpeg nie dał rady:\n{blad[-500:]}")

    if progress:
        progress(1.0)
    return VideoResult(frames, with_faces, len(track_ids),
                       round(time.perf_counter() - start, 2))
