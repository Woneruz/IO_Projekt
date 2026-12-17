"""Wykrywanie wypowiadanych danych osobowych w transkrypcji (WF-13).

Dane osobowe według słownika w dokumentacji: imiona i nazwiska, adresy,
numery telefonów, adresy e-mail, numery PESEL i numery dokumentów.
Imiona i nazwiska wykrywa model spaCy (NER), resztę proste reguły.
"""
import re
from functools import lru_cache

import spacy

SPACY_MODELS = {"pl": "pl_core_news_sm", "en": "en_core_web_sm"}
PERSON_LABELS = {"persName", "PERSON"}  # etykieta osoby w modelu PL i w modelu EN

# Słowa, po których w polskiej wypowiedzi pada nazwa ulicy, a potem numer domu
STREET_WORDS_PL = {"ulica", "ulicy", "ulicę", "ulicą", "ul", "aleja", "alei", "aleję",
                   "plac", "placu", "osiedle", "osiedlu", "os"}
# Słowa, przed którymi w angielskiej wypowiedzi stoi numer i nazwa ulicy
STREET_WORDS_EN = {"street", "st", "road", "rd", "avenue", "ave", "lane", "drive", "square"}
# Słowa między numerem domu a numerem mieszkania: 'mieszkanie 4', 'm. 4', 'łamane przez 4', 'flat 4'
FLAT_WORDS = {"mieszkanie", "mieszkania", "mieszkaniu", "m", "lokal", "lokalu", "lok",
              "łamane", "przez", "numer", "nr", "flat", "apartment", "apt", "unit", "number"}

NUMBER_WORDS = {
    # polskie
    "zero", "jeden", "jedna", "jedno", "dwa", "dwie", "trzy", "cztery", "pięć", "sześć",
    "siedem", "osiem", "dziewięć", "dziesięć", "jedenaście", "dwanaście", "trzynaście",
    "czternaście", "piętnaście", "szesnaście", "siedemnaście", "osiemnaście",
    "dziewiętnaście", "dwadzieścia", "trzydzieści", "czterdzieści", "pięćdziesiąt",
    "sześćdziesiąt", "siedemdziesiąt", "osiemdziesiąt", "dziewięćdziesiąt", "sto",
    "dwieście", "trzysta", "czterysta", "pięćset", "sześćset", "siedemset", "osiemset",
    "dziewięćset", "tysiąc", "tysiące", "tysięcy", "milion", "miliony", "milionów",
    # angielskie
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
    "eighty", "ninety", "hundred", "thousand", "million",
}


def _clean(text):
    """'Kowalski,' -> 'kowalski', 'ul.' -> 'ul' (do porównywania słów)."""
    return re.sub(r"[^\w]", "", text.lower())


def _is_number(text):
    return any(ch.isdigit() for ch in text) or _clean(text) in NUMBER_WORDS


@lru_cache(maxsize=2)
def _nlp(language):
    model = SPACY_MODELS.get(language)
    return spacy.load(model) if model else None


def _persons(words, language):
    """Indeksy słów, które model spaCy uznał za imię lub nazwisko."""
    nlp = _nlp(language)
    if nlp is None:  # język bez modelu: zostają same reguły
        return set()
    # Sklejamy słowa w tekst i zapamiętujemy, od którego znaku zaczyna się każde słowo
    starts, pos = [], 0
    for w in words:
        starts.append(pos)
        pos += len(w.text) + 1  # +1 na spację
    doc = nlp(" ".join(w.text for w in words))
    found = set()
    for ent in doc.ents:
        if ent.label_ in PERSON_LABELS:
            for i, w in enumerate(words):
                # słowo należy do encji, jeśli ich zakresy znaków na siebie zachodzą
                if starts[i] < ent.end_char and ent.start_char < starts[i] + len(w.text):
                    found.add(i)
    return found


def _number_end(words, k):
    """Indeks pierwszego słowa po ciągu liczb od k: 'dwadzieścia sześć' to dwa słowa."""
    while k < len(words) and _is_number(words[k].text):
        k += 1
    return k


def _flat_number(words, start):
    """Numer mieszkania tuż za adresem: 'mieszkanie 4', 'm. 4', 'łamane przez 4', 'flat 4'.

    start to pierwsze słowo po numerze domu (albo po 'Street'). Słowa łączące
    ('mieszkanie', 'przez') zostają słyszalne, tak jak 'ulicy' przed nazwą ulicy.
    """
    k = start
    while k < len(words) and k < start + 3 and _clean(words[k].text) in FLAT_WORDS:
        k += 1
    if k == start or k >= len(words) or not _is_number(words[k].text):
        return set()                                  # brak słowa łączącego albo liczby po nim
    return set(range(k, _number_end(words, k)))


def _addresses(words):
    """Ulica, numer domu i mieszkania: 'ulicy Długiej 26 m. 4', '12 Baker Street, flat 4'."""
    found = set()
    n = len(words)
    for i, w in enumerate(words):
        word = _clean(w.text)
        if word in STREET_WORDS_PL and i + 1 < n:
            found.add(i + 1)                          # nazwa ulicy
            for k in range(i + 1, min(i + 5, n)):     # numer domu w kolejnych słowach
                if _is_number(words[k].text):
                    end = _number_end(words, k)
                    found.update(range(i + 1, end))
                    found |= _flat_number(words, end)
                    break
        elif word in STREET_WORDS_EN:
            address = set()
            k = i - 1
            while k >= 0 and k >= i - 3 and words[k].text[:1].isupper():
                address.add(k)                        # nazwa ulicy (wielkie litery)
                k -= 1
            while k >= 0 and _is_number(words[k].text):
                address.add(k)                        # numer domu przed nazwą: '12', 'flat 4, 12'
                k -= 1
            if address:
                found |= address | _flat_number(words, i + 1)
    return found


def _phone_numbers(words):
    """Ciągi liczb: telefon, PESEL, numer dokumentu. Pojedyncza liczba ('o 10') zostaje."""
    found = set()
    i, n = 0, len(words)
    while i < n:
        if not _is_number(words[i].text):
            i += 1
            continue
        j = i
        while j < n and _is_number(words[j].text):   # j = pierwsze słowo po ciągu liczb
            j += 1
        digits = sum(ch.isdigit() for w in words[i:j] for ch in w.text)
        if digits >= 6 or j - i >= 4:
            found.update(range(i, j))
        i = j
    return found


def _emails(words):
    """Kawałki adresu e-mail. Whisper często tnie adres: 'jan', '.kowalski', '@gmail', '.com'."""
    found = set()
    for i, w in enumerate(words):
        t = w.text.lower()
        if ("@" in t or _clean(t) in {"małpa", "małpą"}
                or (t.startswith(".") and len(t) > 1)
                or re.search(r"[^\W\d_]\.[^\W\d_]", t)):     # litera.kropka.litera, np. jan.kowalski
            found.add(i)
            if t.startswith(".") and i > 0:
                found.add(i - 1)                             # część przed kropką
    return found


def find_personal_data(words, language):
    """Zwraca słowa (Word) do usunięcia z dźwięku, w kolejności występowania."""
    found = (_persons(words, language) | _addresses(words)
             | _phone_numbers(words) | _emails(words))
    return [words[i] for i in sorted(found)]
