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
