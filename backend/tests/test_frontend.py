"""Strona do bety: serwer ją zwraca, a ona woła istniejące endpointy API."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_strona_glowna():
    odp = client.get("/")
    assert odp.status_code == 200
    assert odp.headers["content-type"].startswith("text/html")
    html = odp.text
    assert '<html lang="pl">' in html                     # interfejs po polsku (NF-12)
    for element in ['id="plik"', 'id="k-face"', 'id="k-voice"', 'id="anonimizuj"']:
        assert element in html


def test_strona_uzywa_istniejacych_endpointow():
    sciezki = set(app.openapi()["paths"])
    assert {"/api/materials", "/api/materials/{material_id}/anonymize",
            "/api/materials/{material_id}/result"} <= sciezki
    html = client.get("/").text
    assert '"/api/materials"' in html and "/anonymize?" in html and "/result" in html
