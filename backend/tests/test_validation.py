"""Testy walidacji wgrywanych plików: format, kodek, długość i rozdzielczość (WF-04, WF-05)."""
import pytest

from app.storage.validation import InvalidMediaError, MediaInfo, check_rules, validate_media

MP4 = "mov,mp4,m4a,3gp,3g2,mj2"  # tak ffprobe opisuje kontener MP4 i MOV


def wideo(kodek="h264", kontener=MP4, dlugosc_s=60, szer=1920, wys=1080):
    return MediaInfo(container=kontener, duration_s=dlugosc_s, video_codec=kodek,
                     width=szer, height=wys, audio_codec="aac")


def test_mp4_h264_przyjety():
    assert check_rules(wideo("h264"), ".mp4") == []


def test_mov_h265_przyjety():
    assert check_rules(wideo("hevc"), ".mov") == []


def test_mp3_przyjety():
    mp3 = MediaInfo(container="mp3", duration_s=60, video_codec=None,
                    width=None, height=None, audio_codec="mp3")
    assert check_rules(mp3, ".mp3") == []


def test_avi_odrzucony():
    powody = check_rules(wideo("mpeg4", kontener="avi"), ".avi")
    assert len(powody) == 1 and "Nieobsługiwany format" in powody[0]


def test_nieobslugiwany_kodek_odrzucony():
    powody = check_rules(wideo("vp9"), ".mp4")
    assert len(powody) == 1 and "vp9" in powody[0]


def test_avi_przemianowane_na_mp4_odrzucone():
    powody = check_rules(wideo("mpeg4", kontener="avi"), ".mp4")
    assert any("nie pasuje do rozszerzenia" in p for p in powody)


def test_30_minut_przyjety():
    assert check_rules(wideo(dlugosc_s=30 * 60), ".mp4") == []


def test_31_minut_odrzucony():
    powody = check_rules(wideo(dlugosc_s=31 * 60), ".mp4")
    assert powody == ["Materiał trwa 31 min 0 s, a może trwać najwyżej 30 min."]


def test_720p_przyjety():
    assert check_rules(wideo(szer=1280, wys=720), ".mp4") == []


def test_4k_przyjety():
    assert check_rules(wideo(szer=3840, wys=2160), ".mp4") == []


def test_pionowy_z_telefonu_przyjety():
    assert check_rules(wideo(szer=1080, wys=1920), ".mov") == []


def test_480p_odrzucony():
    powody = check_rules(wideo(szer=854, wys=480), ".mp4")
    assert powody == ["Rozdzielczość 854×480 jest za mała. Minimum to 720p (1280×720)."]


def test_powyzej_4k_odrzucony():
    powody = check_rules(wideo(szer=7680, wys=4320), ".mp4")
    assert len(powody) == 1 and "za duża" in powody[0]


def test_uszkodzony_plik_odrzucony(tmp_path):
    plik = tmp_path / "uszkodzony.mp4"
    plik.write_bytes(b"to nie jest film" * 100)
    with pytest.raises(InvalidMediaError, match="uszkodzony"):
        validate_media(plik)
