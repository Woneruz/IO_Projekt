# Backend

Serwer systemu: Python 3.12, FastAPI. Podfoldery `app/` odpowiadają komponentom z rozdziału 10 dokumentacji ([docs/DIW.md](../docs/DIW.md)).

| Folder | Komponent |
|---|---|
| `app/access/` | K1. Dostęp i administracja |
| `app/storage/` | K2. Przyjmowanie i przechowywanie |
| `app/anonymizer/` | K3. Silnik anonimizacji |
| `app/live/` | K4. Transmisja na żywo |
| `app/stats/` | Statystyki |

## Uruchomienie API

Z katalogu `backend`, po instalacji zależności (`pip install -r requirements.txt`):

```
uvicorn app.main:app --reload
```

Opis API z możliwością wysłania pliku z przeglądarki: http://127.0.0.1:8000/docs
