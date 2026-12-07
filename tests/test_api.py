from fastapi.testclient import TestClient
import pytest

from backend import main


@pytest.mark.deployment
def test_api_exposes_current_clock_and_search_without_inference():
    client = TestClient(main.app)
    health = client.get("/api/health")
    assert health.status_code == 200
    meta = client.get("/api/meta").json()
    assert len(meta["courts"]) == 928
    assert meta["coverage"]["30"] == 385
    assert health.json()["today"] == meta["today"]
    result = client.get("/api/courts",params={"q":"banda aceh"}).json()
    assert result and all("BANDA ACEH" in r["court_name"] for r in result)
    assert client.post("/api/predict",json={"court_name":"unknown"}).status_code == 422


@pytest.mark.deployment
def test_map_serves_retained_local_provinces():
    client = TestClient(main.app)
    response = client.get("/api/provinces")
    assert response.status_code == 200
    assert len(response.json()["features"]) == 38


def test_source_api_reports_missing_catalog_without_exposing_local_paths(tmp_path, monkeypatch):
    import backend.catalog as catalog_module

    main.get_catalog.cache_clear()
    main.predictor.cache_clear()
    monkeypatch.setattr(catalog_module, "DEFAULT_CATALOG", tmp_path / "missing.json")
    try:
        client = TestClient(main.app)
        assert client.get("/api/health").status_code == 200
        assert "/api/predict" in client.get("/openapi.json").json()["paths"]
        for path in ("/api/meta", "/api/courts", "/api/provinces"):
            response = client.get(path)
            assert response.status_code == 503
            assert response.json()["detail"] == "The court catalog is unavailable. Install the matching inference bundle."
        response = client.post("/api/predict", json={
            "court_name": "Example Court", "checkpoint": 0, "elapsed_days": 0, "pending": True,
        })
        assert response.status_code == 503
    finally:
        main.get_catalog.cache_clear()
        main.predictor.cache_clear()
