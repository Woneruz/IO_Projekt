# Moduł obrazu

Wykrywanie i śledzenie twarzy, tablic rejestracyjnych i tekstu w kadrze, rozpoznawanie reportera na podstawie zdjęć, nieodwracalne maskowanie.

Wymagania: WF-07, WF-08, WF-09, WF-10, WF-11, NF-01, NF-02, NF-03.

## Wykrywanie twarzy (WF-07)

`faces.py`: klasa `FaceDetector` z metodą `detect(klatka)`, która zwraca listę `Detection` (prostokąt `x, y, w, h` w pikselach klatki i pewność `score`). Detektor to YuNet z OpenCV: mały, działa na CPU.

Model nie jest w repozytorium. Pobranie (jednorazowo, przy instalacji, z kontrolą sumy SHA-256):

```
cd backend
python -m app.anonymizer.image.faces
```

Testy: `pytest tests/test_faces.py`.

## Śledzenie twarzy (WF-09)

`tracking.py`: klasa `FaceTracker`. Dla każdej klatki wywołujemy `update(wykrycia, frame_size)` i dostajemy listę `TrackedFace` do zamaskowania, każda ze stałym numerem `track_id`.

- Wykrycia są łączone ze ścieżkami po pokryciu prostokątów (IoU, próg 0,3).
- Gdy detektor zgubi twarz, maska zostaje jeszcze przez `max_missed` klatek (domyślnie 15, czyli 0,5 s przy 30 kl./s) i przesuwa się z ostatnią prędkością twarzy. Takie twarze mają `predicted=True`.
- Twarz, która wróci w tym czasie, zachowuje swój numer.

Testy: `pytest tests/test_tracking.py` (w tym odpowiednik T-06 na sztucznym filmie).

## Maskowanie twarzy (WF-10)

`masking.py`: funkcja `mask_faces(klatka, twarze, method=...)` nadpisuje twarze w klatce, więc nie da się ich odtworzyć z wyniku. Przyjmuje zarówno wykrycia z `FaceDetector`, jak i ścieżki z `FaceTracker`.

- `method="pixelate"` (domyślnie): pikselizacja grubymi blokami, twarz dzielona na najwyżej 8 x 8 bloków.
- `method="fill"`: jednolite wypełnienie kolorem `color` (domyślnie czarnym).
- Prostokąt jest powiększany o `margin` (domyślnie 15% z każdej strony), żeby zakryć brzegi twarzy.

Testy: `pytest tests/test_masking.py`. Jeden z nich sprawdza, że po zamaskowaniu detektor nie znajduje już twarzy.

## Anonimizacja całego filmu

`pipeline.py`: funkcja `anonymize_video(wejście, wynik, method="pixelate")` łączy wykrywanie, śledzenie i maskowanie dla każdej klatki filmu i zapisuje wynik z oryginalnym dźwiękiem (kopiowanym bez ponownego kodowania). Kodek obrazu zostaje ten sam co w źródle: H.264 albo H.265 (WF-16).

- `progress`: opcjonalna funkcja dostająca postęp od 0 do 1 (WF-24).
- Zwraca `VideoResult`: liczbę klatek, klatek z twarzami, różnych twarzy i czas przetwarzania (do wydajności, WF-22).

```python
from app.anonymizer.image.pipeline import anonymize_video
wynik = anonymize_video("film.mp4", "film_anonim.mp4")
```

Testy: `pytest tests/test_image_pipeline.py`.

## Rozpoznawanie reportera (WF-11)

`reporter.py`: z każdego zdjęcia referencyjnego liczymy odcisk twarzy (wektor 128 liczb z modelu SFace z OpenCV). Twarz w filmie jest reporterem, gdy jej odcisk jest dostatecznie podobny do któregoś ze zdjęć (podobieństwo kosinusowe od 0,363, próg zalecany przez autorów modelu).

```python
from app.anonymizer.image.faces import FaceDetector
from app.anonymizer.image.reporter import FaceEmbedder, ReporterProfile

detektor, embedder = FaceDetector(), FaceEmbedder()
profil = ReporterProfile.from_photos(["reporter1.jpg", "reporter2.png"], detektor, embedder)
twarz = detektor.detect(klatka)[0]
profil.matches(embedder.embed(klatka, twarz))  # True = reporter, nie maskujemy
```

Model SFace pobiera to samo polecenie co YuNet (`python -m app.anonymizer.image.faces`). `Detection` ma teraz też pole `landmarks` (5 punktów twarzy), potrzebne do wyrównania twarzy przed rozpoznaniem.

Testy: `pytest tests/test_reporter.py`.
