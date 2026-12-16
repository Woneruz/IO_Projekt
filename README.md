# IO_Projekt

Projekt zespołowy z Inżynierii Oprogramowania (AGH, 2026/27): system automatycznej anonimizacji nagrań wideo i audio dla ReportersWatch Sp. z o.o.

Zespół: Joanna Żupnik, Marcel Kuźma, Arkadiusz Baran

## Dokumentacja

- [Dokumentacja inżynierii wymagań](docs/DIW.md)

## Struktura repozytorium

- `docs/` – dokumentacja inżynierii wymagań i rysunki
- `backend/` – serwer (Python 3.12, FastAPI); podfoldery `app/` odpowiadają komponentom z rozdziału 10 dokumentacji
- `frontend/` – interfejs webowy (TypeScript, React)
- `.env.example` – wzór ustawień (prawdziwy plik `.env` nie trafia do repozytorium)

## Uruchomienie (wersja beta)

Potrzebne: Python 3.12 oraz ffmpeg razem z ffprobe w zmiennej PATH.

```
cd backend
python -m venv .venv
.venv\Scripts\activate                     # Linux i macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download pl_core_news_sm
python -m spacy download en_core_web_sm
python -m app.anonymizer.image.faces       # model wykrywania twarzy
uvicorn app.main:app --reload
```

Model rozpoznawania mowy (Whisper) pobiera się sam przy pierwszej anonimizacji dźwięku.

Strona dla redaktora: http://127.0.0.1:8000/ (tymczasowa wersja do bety, opis w `frontend/README.md`). Wgranie pliku, wybór kategorii FACE i VOICE, podgląd i pobranie wyniku.

Te same kroki są dostępne bezpośrednio w API, na stronie http://127.0.0.1:8000/docs:

1. `POST /api/materials`: wgranie pliku MP4, MOV albo MP3. Odpowiedź zawiera `id` materiału.
2. `POST /api/materials/{id}/anonymize`: anonimizacja w kategoriach `FACE` i `VOICE`. Odpowiedź podaje liczbę zamaskowanych twarzy i wyciszonych słów.
3. `GET /api/materials/{id}/result`: pobranie wyniku w formacie wejściowym.

Testy, z katalogu `backend`: `python -m pytest tests`.

W kolejnych przyrostach: docelowy interfejs w React, zatwierdzanie wyniku przez redaktora przed eksportem, kategoria TXT, logowanie, szyfrowanie oryginałów i transmisja na żywo.
