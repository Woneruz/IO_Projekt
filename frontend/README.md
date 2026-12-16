# K5. Interfejs webowy

TypeScript, React. Wgrywanie plików, wybór kategorii FACE / TXT / VOICE, profil reportera, podgląd i korekta wyniku, statystyki. Interfejs po polsku, zgodny z WCAG 2.1 AA.

Wymagania: WF-04, WF-06, WF-11, WF-15, WF-16, WF-22, WF-23, WF-24, NF-10, NF-12.

Szkic ekranu głównego: [docs/img/szkic-ekranu-glownego.png](../docs/img/szkic-ekranu-glownego.png).

## Wersja beta

`beta/index.html` to tymczasowa strona do wersji beta: jeden plik HTML z JavaScriptem, bez budowania. Serwuje ją backend pod adresem http://127.0.0.1:8000/ (uruchomienie w głównym README). Układ odpowiada szkicowi ekranu w zakresie MVP:

- lewa kolumna: wgranie pliku (przycisk albo przeciągnięcie), lista materiałów z sesji, przyczyna odrzucenia przy złym pliku,
- środek: podgląd oryginału i wyniku, pobranie wyniku, statystyki (usunięte słowa, wydajność, przetworzone dane),
- prawa kolumna: kategorie FACE i VOICE (TXT w kolejnym przyroście), liczba zamaskowanych twarzy i lista wyciszonych słów z czasami.

Nie ma jeszcze logowania, poprawiania masek, zatwierdzania przed eksportem, profilu reportera ani transmisji na żywo. Docelowy interfejs w React zastąpi tę stronę.

Testy: `python -m pytest tests/test_frontend.py` (z katalogu `backend`).
