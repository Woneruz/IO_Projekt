# K2. Przyjmowanie i przechowywanie

Walidacja plików wejściowych, szyfrowanie AES-256, zapis oryginałów i wyników, usuwanie danych po upływie retencji, odtworzenie oryginału dla osoby uprawnionej. Tylko ten moduł ma dostęp do magazynu i kluczy szyfrujących.

Wymagania: WF-04, WF-05, WF-19, WF-20, WF-21, NF-07, NF-09.

## Wgrywanie plików (WF-04, WF-05)

`POST /api/materials` przyjmuje jeden plik w polu `file` (formularz `multipart/form-data`).

- Plik jest zapisywany w `data/uploads` pod losowym identyfikatorem, a nie pod nazwą od użytkownika.
- Potem przechodzi walidację z `validation.py`: format, kodek, długość i rozdzielczość.
- Poprawny plik: odpowiedź 201 z polami jak w strukturze Material (rozdział 7.2), status `uploaded`.
- Niepoprawny plik: odpowiedź 400 z przyczyną odrzucenia w polu `detail`, plik jest usuwany z dysku.

Szyfrowanie oryginałów i retencja (WF-19 do WF-21) są poza MVP.

Testy: `python -m pytest tests/test_upload.py`.
