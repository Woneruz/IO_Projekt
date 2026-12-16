"""Punkt startowy API (FastAPI).

Uruchomienie z katalogu backend: uvicorn app.main:app --reload
Opis API w przeglądarce: http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI

from .anonymizer.routes import router as anonymizer_router
from .storage.upload import router as upload_router

app = FastAPI(title="System anonimizacji nagrań")
app.include_router(upload_router)
app.include_router(anonymizer_router)
