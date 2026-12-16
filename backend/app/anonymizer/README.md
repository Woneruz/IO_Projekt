# K3. Silnik anonimizacji

Łączy moduł obrazu, moduł dźwięku i obsługę multimediów: maskowanie, usuwanie słów, zmiana głosu i złożenie materiału wynikowego. Modele działają lokalnie, bez wysyłania danych do usług zewnętrznych.

Wymagania: WF-06, WF-15, WF-16, NF-08.

## Silnik (`pipeline.py`)

`anonymize_file(wejście, wynik, kategorie)` przetwarza jeden plik w kategoriach `FACE` i `VOICE` (TXT w kolejnym przyroście):

1. `VOICE`: moduł dźwięku (`audio.anonymize_audio`) zapisuje kopię materiału z wyciszonymi wypowiadanymi danymi osobowymi. Obraz w tej kopii jest nietknięty. Bez `VOICE` dalej idzie oryginał.
2. `FACE`: moduł obrazu (`image.pipeline.anonymize_video`) maskuje twarze w każdej klatce pliku z punktu 1 i kopiuje z niego dźwięk. Wynik ma więc od razu zamaskowane twarze i wyciszone słowa, w tym samym kontenerze, kodeku i rozdzielczości co źródło.

Zwraca liczbę zamaskowanych twarzy i przetworzonych klatek, wyciszone słowa z ich czasami oraz czas przetwarzania.

## API (`routes.py`)

- `POST /api/materials/{id}/anonymize?categories=FACE&categories=VOICE`: anonimizuje wgrany materiał, wynik zapisuje w `data/results`. W MVP przetwarzanie trwa do końca żądania.
- `GET /api/materials/{id}/result`: pobranie wyniku.

Testy: `python -m pytest tests/test_anonymize.py`.
