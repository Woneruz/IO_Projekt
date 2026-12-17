"""Testy wykrywania danych osobowych w transkrypcji (WF-13, T-08). Bez nagrań i bez Whispera."""
from app.anonymizer.audio.pii import find_personal_data
from app.anonymizer.audio.transcribe import Word


def slowa(tekst):
    """Lista Word z tekstu; każde słowo trwa 100 ms (czasy nie są tu ważne)."""
    return [Word(t, i * 100, i * 100 + 90) for i, t in enumerate(tekst.split())]


def usuniete(tekst, jezyk="pl"):
    return [w.text for w in find_personal_data(slowa(tekst), jezyk)]


def test_t08_imie_nazwisko_adres():
    tekst = "Nazywam się Jan Kowalski, mieszkam przy ulicy Długiej 5."
    assert usuniete(tekst) == ["Jan", "Kowalski,", "Długiej", "5."]


def test_numer_domu_slownie():
    assert usuniete("mieszkam przy ulicy Długiej pięć") == ["Długiej", "pięć"]


def test_numer_mieszkania():
    tekst = "Mieszkam na ulicy Długiej, 26, mieszkanie 4, w Krakowie."
    assert usuniete(tekst) == ["Długiej,", "26,", "4,"]


def test_numer_mieszkania_skrot_i_lamane_przez():
    assert usuniete("ulicy Długiej 26 m. 4 obok") == ["Długiej", "26", "4"]
    assert usuniete("ulicy Długiej 26 łamane przez 4 obok") == ["Długiej", "26", "4"]


def test_numer_domu_z_dwoch_slow():
    assert usuniete("mieszkam przy ulicy Długiej dwadzieścia sześć") == [
        "Długiej", "dwadzieścia", "sześć"]


def test_slowo_mieszkanie_bez_adresu_zostaje():
    assert usuniete("kupiłem mieszkanie 50 metrów od parku") == []


def test_angielski_numer_mieszkania():
    assert usuniete("I live at 12 Baker Street, flat 4, in London.", "en") == [
        "12", "Baker", "4,"]
    assert usuniete("I live at Flat 4, 12 Baker Street in London.", "en") == [
        "4,", "12", "Baker"]


def test_numer_telefonu():
    assert usuniete("proszę dzwonić pod numer 600 123 456 albo pisać") == ["600", "123", "456"]


def test_pesel():
    assert usuniete("mój PESEL to 90010112345 dziękuję") == ["90010112345"]


def test_email():
    assert usuniete("piszcie na jan.kowalski@gmail.com dziękuję") == ["jan.kowalski@gmail.com"]


def test_email_pociety_przez_whispera():
    assert usuniete("pisać na adresjan .kowalski @gmail .com. Spotkanie") == [
        "adresjan", ".kowalski", "@gmail", ".com."]


def test_pojedyncza_liczba_zostaje():
    assert usuniete("Spotkanie jest o 10 w sali 5.") == []


def test_wypowiedz_bez_danych():
    assert usuniete("Dzisiaj jest ładna pogoda i dużo ludzi w parku.") == []


def test_angielski_imie_i_adres():
    tekst = "My name is John Smith and I live at 12 Baker Street in London."
    assert usuniete(tekst, "en") == ["John", "Smith", "12", "Baker"]
