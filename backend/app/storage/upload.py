"""Wgrywanie pliku przez API (WF-04) z walidacją (WF-05)."""
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile

from .validation import InvalidMediaError, validate_media

# Folder na wgrane pliki: data/uploads w katalogu głównym repo (data/ nie trafia do repozytorium)
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "data" / "uploads"

# Nazwy kodeków jak w strukturze Material w rozdziale 7.2 dokumentacji
CODECS = {"h264": "H264", "hevc": "H265"}

router = APIRouter(prefix="/api")


@router.post("/materials", status_code=201)
def upload_material(file: UploadFile):
    """Przyjmuje jeden plik. Poprawny zapisuje, niepoprawny odrzuca z podaniem przyczyny."""
    # Nazwa pliku na dysku to losowy identyfikator, a nie nazwa od użytkownika.
    # Dzięki temu nazwa typu "../../plik.mp4" nie zapisze niczego poza folderem.
    material_id = str(uuid.uuid4())
    extension = Path(file.filename or "").suffix.lower()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / f"{material_id}{extension}"

    # Kopiujemy kawałkami, bez wczytywania całego pliku do pamięci (4K, 30 min to kilka GB)
    with path.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    try:
        info = validate_media(path)
    except InvalidMediaError as e:
        path.unlink()  # odrzucony plik nie zostaje na dysku
        raise HTTPException(status_code=400, detail=str(e))

    # Pola jak w strukturze Material (rozdział 7.2)
    return {
        "id": material_id,
        "type": "audio" if extension == ".mp3" else "video",
        "container": extension.lstrip(".").upper(),
        "codec": CODECS.get(info.video_codec, "none"),
        "width": info.width,
        "height": info.height,
        "duration_s": round(info.duration_s),
        "size_bytes": path.stat().st_size,
        "status": "uploaded",
    }
