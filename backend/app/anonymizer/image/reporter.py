"""Rozpoznawanie reportera po twarzy (WF-11).

Redaktor wgrywa zdjęcia referencyjne reportera (co najmniej jedno, en face).
Z każdego zdjęcia liczymy „odcisk” twarzy: wektor 128 liczb z modelu SFace
(cv2.FaceRecognizerSF). Twarz w filmie uznajemy za reportera, gdy jej odcisk jest
dostatecznie podobny (podobieństwo kosinusowe) do któregoś ze zdjęć.

Model SFace (ok. 37 MB) pobiera się razem z modelem wykrywania:

    cd backend
    python -m app.anonymizer.image.faces
"""
from pathlib import Path

import cv2
import numpy as np

from .faces import fetch_model

MODEL_NAME = "face_recognition_sface_2021dec.onnx"
MODEL_URL = (
    "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/"
    "models/face_recognition_sface/" + MODEL_NAME
)
MODEL_SHA256 = "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[3] / "models" / MODEL_NAME
# Próg podobieństwa zalecany przez autorów modelu SFace dla miary kosinusowej
DEFAULT_THRESHOLD = 0.363


def download_model(path=DEFAULT_MODEL_PATH):
    """Pobiera model SFace (rozpoznawanie twarzy)."""
    return fetch_model(MODEL_URL, MODEL_SHA256, path)


class FaceEmbedder:
    """Liczy odcisk twarzy (wektor 128 liczb) dla wykrycia z FaceDetector."""

    def __init__(self, model_path=DEFAULT_MODEL_PATH):
        model_path = Path(model_path)
        if not model_path.exists():
            raise FileNotFoundError(
                f"Brak modelu {model_path}. Pobierz go: "
                "cd backend && python -m app.anonymizer.image.faces"
            )
        self._net = cv2.FaceRecognizerSF.create(str(model_path), "")

    def embed(self, frame, detection):
        """Wyrównuje twarz według 5 punktów i zwraca jej znormalizowany odcisk."""
        if detection.landmarks is None:
            raise ValueError("Wykrycie nie ma punktów twarzy (landmarks).")
        row = np.array([detection.x, detection.y, detection.w, detection.h,
                        *detection.landmarks, detection.score], np.float32)
        aligned = self._net.alignCrop(frame, row)
        feature = self._net.feature(aligned).flatten()
        return feature / np.linalg.norm(feature)


class ReporterProfile:
    """Odciski twarzy reportera ze zdjęć referencyjnych."""

    def __init__(self, embeddings, threshold=DEFAULT_THRESHOLD):
        self.embeddings = np.asarray(embeddings, np.float32)  # tablica N x 128
        self.threshold = threshold

    @classmethod
    def from_photos(cls, photos, detector, embedder, threshold=DEFAULT_THRESHOLD):
        """Tworzy profil ze zdjęć (ścieżki do JPG/PNG albo obrazy z OpenCV).

        Na każdym zdjęciu bierzemy największą twarz. Zdjęcie bez twarzy to błąd,
        żeby redaktor od razu wiedział, że trzeba wgrać inne.
        """
        embeddings = []
        for nr, photo in enumerate(photos, start=1):
            is_path = isinstance(photo, (str, Path))
            name = Path(photo).name if is_path else f"nr {nr}"
            image = cv2.imread(str(photo)) if is_path else photo
            if image is None:
                raise ValueError(f"Nie da się wczytać zdjęcia {name}.")
            faces = detector.detect(image)
            if not faces:
                raise ValueError(f"Na zdjęciu {name} nie znaleziono twarzy.")
            largest = max(faces, key=lambda f: f.w * f.h)
            embeddings.append(embedder.embed(image, largest))
        if not embeddings:
            raise ValueError("Potrzebne jest co najmniej jedno zdjęcie reportera.")
        return cls(embeddings, threshold)

    def similarity(self, embedding):
        """Największe podobieństwo (od -1 do 1) do któregoś ze zdjęć reportera."""
        return float(np.max(self.embeddings @ embedding))

    def matches(self, embedding):
        """True, gdy twarz o tym odcisku to reporter (nie maskujemy jej)."""
        return self.similarity(embedding) >= self.threshold
