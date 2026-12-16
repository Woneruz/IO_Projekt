"""Wykrywanie twarzy w pojedynczej klatce (WF-07).

Używa detektora YuNet z OpenCV (cv2.FaceDetectorYN). Model jest mały (ok. 230 kB),
działa na CPU i nie wymaga PyTorcha. Plik modelu nie trafia do repozytorium
(.gitignore blokuje *.onnx), dlatego pobiera się go raz przy instalacji:

    cd backend
    python -m app.anonymizer.image.faces

To polecenie pobiera też model rozpoznawania reportera (reporter.py). Samo wykrywanie nie łączy się z internetem (NF-08).
"""
import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import cv2

MODEL_NAME = "face_detection_yunet_2023mar.onnx"
MODEL_URL = (
    "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/"
    "models/face_detection_yunet/" + MODEL_NAME
)
# Suma kontrolna chroni przed uszkodzonym albo podmienionym plikiem modelu
MODEL_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
# backend/models/ (parents[3] to katalog backend)
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[3] / "models" / MODEL_NAME


@dataclass
class Detection:
    """Wykryta twarz: prostokąt ograniczający w pikselach klatki i pewność detektora."""
    x: int        # lewy górny róg
    y: int
    w: int        # szerokość
    h: int        # wysokość
    score: float  # pewność od 0 do 1
    # 5 punktów twarzy jako 10 liczb: oczy, nos, kąciki ust (x1, y1, ..., x5, y5).
    # Potrzebne do wyrównania twarzy przy rozpoznawaniu reportera (reporter.py).
    landmarks: tuple = None


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fetch_model(url, sha256, path):
    """Pobiera plik modelu, jeśli go jeszcze nie ma, i sprawdza sumę kontrolną."""
    path = Path(path)
    if path.exists() and _sha256(path) == sha256:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    urllib.request.urlretrieve(url, tmp)
    if _sha256(tmp) != sha256:
        tmp.unlink()
        raise RuntimeError("Pobrany model ma złą sumę kontrolną, nie zapisuję go.")
    tmp.replace(path)
    return path


def download_model(path=DEFAULT_MODEL_PATH):
    """Pobiera model YuNet (wykrywanie twarzy)."""
    return fetch_model(MODEL_URL, MODEL_SHA256, path)


def _clip(x, y, w, h, frame_w, frame_h):
    """Przycina prostokąt do granic klatki (twarz przy krawędzi może z niej wystawać)."""
    x1, y1 = max(0, x), max(0, y)
    x2, y2 = min(frame_w, x + w), min(frame_h, y + h)
    return x1, y1, max(0, x2 - x1), max(0, y2 - y1)


class FaceDetector:
    """Detektor twarzy. Tworzymy go raz i wywołujemy detect() dla każdej klatki."""

    def __init__(self, model_path=DEFAULT_MODEL_PATH, score_threshold=0.6,
                 nms_threshold=0.3):
        model_path = Path(model_path)
        if not model_path.exists():
            raise FileNotFoundError(
                f"Brak modelu {model_path}. Pobierz go: "
                "cd backend && python -m app.anonymizer.image.faces"
            )
        # score_threshold: poniżej tej pewności wykrycie jest odrzucane.
        # nms_threshold: łączy nakładające się prostokąty tej samej twarzy.
        self._net = cv2.FaceDetectorYN.create(
            str(model_path), "", (320, 320), score_threshold, nms_threshold, 5000
        )
        self._size = None

    def detect(self, frame):
        """Zwraca listę twarzy w klatce BGR (tablica numpy H x W x 3 z OpenCV)."""
        frame_h, frame_w = frame.shape[:2]
        if self._size != (frame_w, frame_h):  # rozmiar ustawiamy tylko przy zmianie
            self._net.setInputSize((frame_w, frame_h))
            self._size = (frame_w, frame_h)
        _, faces = self._net.detect(frame)
        if faces is None:
            return []
        detections = []
        # Każdy wiersz: x, y, w, h, 5 punktów twarzy (oczy, nos, kąciki ust), pewność
        for row in faces:
            x, y, w, h = _clip(int(round(row[0])), int(round(row[1])),
                               int(round(row[2])), int(round(row[3])),
                               frame_w, frame_h)
            if w > 0 and h > 0:
                detections.append(Detection(x, y, w, h, float(row[14]),
                                            tuple(float(v) for v in row[4:14])))
        return detections


if __name__ == "__main__":
    from .reporter import download_model as download_reporter_model
    print(f"Model zapisany w {download_model()}")
    print(f"Model zapisany w {download_reporter_model()}")
