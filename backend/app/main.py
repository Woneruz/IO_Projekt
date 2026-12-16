"""Punkt startowy API (FastAPI).

Uruchomienie z katalogu backend: uvicorn app.main:app --reload
Strona dla redaktora: http://127.0.0.1:8000/
Opis API w przeglądarce: http://127.0.0.1:8000/docs
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from .anonymizer.routes import router as anonymizer_router
from .storage.upload import router as upload_router

# Tymczasowa strona do bety (frontend/beta), docelowo interfejs w React (rozdział 10, K5)
STRONA = Path(__file__).resolve().parents[2] / "frontend" / "beta" / "index.html"

app = FastAPI(title="System anonimizacji nagrań")
app.include_router(upload_router)
app.include_router(anonymizer_router)


@app.get("/", include_in_schema=False)
def strona():
    return FileResponse(STRONA)
