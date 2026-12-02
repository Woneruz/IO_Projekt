"""Testy walidacji wgrywanych plików: format i kodek (WF-04)."""
import pytest

from app.storage.validation import InvalidMediaError, MediaInfo, check_rules, validate_media

MP4 = "mov,mp4,m4a,3gp,3g2,mj2"  # tak ffprobe opisuje kontener MP4 i MOV


def wideo(kodek="h264", kontener=MP4):
    return MediaInfo(container=kontener, duration_s=60, video_codec=kodek,
                     width=1920, height=1080, audio_codec="aac")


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


def test_uszkodzony_plik_odrzucony(tmp_path):
    plik = tmp_path / "uszkodzony.mp4"
    plik.write_bytes(b"to nie jest film" * 100)
    with pytest.raises(InvalidMediaError, match="uszkodzony"):
        validate_media(plik)
