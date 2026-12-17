# Moduł dźwięku

Rozpoznawanie mowy PL i EN z czasami słów, wykrywanie wypowiadanych danych osobowych, podział na mówców, rozpoznawanie głosu reportera na podstawie próbki, zmiana głosu pozostałych mówców.

Wymagania: WF-12, WF-13, WF-14, NF-04.

## Stan

Gotowe: WF-12 (rozpoznawanie mowy z czasami słów) i WF-13 (wykrywanie i wyciszanie wypowiadanych danych osobowych).
Do zrobienia: WF-14 (podział na mówców, głos reportera, zmiana głosu).

## Użycie

Inne części systemu wołają tylko `anonymize_audio()`:

```python
from app.anonymizer.audio import anonymize_audio

wynik = anonymize_audio("wejscie.mp4", "wynik.mp4")
wynik.language        # 'pl' albo 'en'
wynik.words           # cała transkrypcja: lista Word(text, start_ms, end_ms)
wynik.removed_words   # słowa wyciszone jako dane osobowe
wynik.words_removed   # liczba usuniętych słów (statystyka WF-22)
```

## Jak to działa

1. `media/ffmpeg_tools.extract_audio`: dźwięk do WAV 16 kHz mono, tylko do rozpoznawania mowy.
2. `transcribe.transcribe`: faster-whisper (domyślnie model `small` na CPU), każde słowo z czasem.
3. `pii.find_personal_data`: imiona i nazwiska wykrywa spaCy (NER), adresy (ulica, numer domu i mieszkania), numery telefonów, PESEL, numery dokumentów i e-maile proste reguły.
4. `media/ffmpeg_tools.mute_segments`: wycisza te słowa w oryginalnej ścieżce dźwiękowej z zapasem 100 ms z każdej strony. Obraz kopiuje bez zmian, metadane źródła usuwa.

Modele spaCy instaluje się osobno, z katalogu `backend`:

```
python -m spacy download pl_core_news_sm
python -m spacy download en_core_web_sm
```

## Testy

Z katalogu `backend`:

```
python -m pytest tests/test_pii.py tests/test_mute.py
```

Testy nie potrzebują nagrań ani Whispera.

Test akceptacyjny T-08 na prawdziwym nagraniu:

```
python -m pytest tests/test_audio_t08.py
```

Potrzebuje pliku `data/t08.mp4` w katalogu głównym repo, czyli nagrania zdania „Nazywam się Jan Kowalski, mieszkam przy ulicy Długiej 5”. Folder `data/` nie trafia do repozytorium, więc bez nagrania test jest pomijany. Przy pierwszym uruchomieniu pobiera się model Whispera.
