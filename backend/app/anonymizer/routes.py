"""API silnika anonimizacji: uruchomienie przetwarzania i pobranie wyniku."""
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from ..storage import upload
from .pipeline import anonymize_file

# Wyniki: data/results w katalogu głównym repo (data/ nie trafia do repozytorium)
RESULT_DIR = Path(__file__).resolve().parents[3] / "data" / "results"

router = APIRouter(prefix="/api")


def _find(folder, material_id):
    """Plik materiału w folderze. material_id jest typu UUID, więc nie da się podać np. '*'."""
    files = list(folder.glob(f"{material_id}.*"))
    return files[0] if files else None


@router.post("/materials/{material_id}/anonymize")
def anonymize(material_id: uuid.UUID, categories: list[Literal["FACE", "VOICE"]] = Query()):
    """Anonimizuje wgrany materiał w wybranych kategoriach. W MVP przetwarzanie trwa do końca żądania."""
    source = _find(upload.UPLOAD_DIR, material_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Nie ma wgranego materiału o tym identyfikatorze.")
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    wynik = anonymize_file(source, RESULT_DIR / source.name, categories)
    return {
        "id": str(material_id),
        "status": "review",  # wynik czeka na przegląd redaktora (rozdział 7.2)
        "categories": sorted(set(categories)),
        "faces": wynik.faces,
        "words_removed": wynik.words_removed,
        "removed_words": [{"text": w.text, "start_ms": w.start_ms, "end_ms": w.end_ms}
                          for w in wynik.removed_words],
        "processing_time_s": round(wynik.processing_time_s, 1),
    }


@router.get("/materials/{material_id}/result")
def download_result(material_id: uuid.UUID):
    """Pobranie pliku wynikowego w formacie wejściowym."""
    result = _find(RESULT_DIR, material_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Nie ma wyniku dla tego materiału.")
    return FileResponse(result, filename=f"zanonimizowany{result.suffix}")
