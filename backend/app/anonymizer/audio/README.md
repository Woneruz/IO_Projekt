# Moduł dźwięku

Rozpoznawanie mowy PL i EN z czasami słów, wykrywanie wypowiadanych danych osobowych, podział na mówców, rozpoznawanie głosu reportera na podstawie próbki, zmiana głosu pozostałych mówców.

Wymagania: WF-12, WF-13, WF-14, NF-04.

## Stan

Gotowe: rozpoznawanie mowy z czasami słów (WF-12) i wykrywanie wypowiadanych danych osobowych w transkrypcji (część WF-13).
Do zrobienia: wyciszanie wykrytych słów w nagraniu (reszta WF-13), WF-14.

## Wykrywanie danych osobowych

`pii.find_personal_data(words, language)` dostaje listę `Word` z transkrypcji i zwraca słowa do usunięcia. Imiona i nazwiska wykrywa spaCy (NER), adresy, numery telefonów, PESEL, numery dokumentów i e-maile proste reguły.

Modele spaCy instaluje się osobno, z katalogu `backend`:

```
python -m spacy download pl_core_news_sm
python -m spacy download en_core_web_sm
```

## Testy

Z katalogu `backend`:

```
python -m pytest tests/test_pii.py
```

Testy nie potrzebują nagrań ani Whispera.
