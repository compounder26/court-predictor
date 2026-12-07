"""Local API and compiled frontend. All model access is read-only."""
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .catalog import APP_ROOT, Catalog
from .domain import PredictionRequest, jakarta_today
from .predictor import Predictor

app = FastAPI(title="Court Predictor", version="0.1.0")


@lru_cache(maxsize=1)
def get_catalog() -> Catalog:
    # Source-only checkouts can still serve the API schema and health endpoint.
    try:
        return Catalog()
    except (OSError, ValueError, KeyError) as error:
        raise HTTPException(503, "The court catalog is unavailable. Install the matching inference bundle.") from error


@lru_cache(maxsize=1)
def predictor() -> Predictor:
    return Predictor(get_catalog())


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "frozen_models_only", "today": jakarta_today().isoformat()}


@app.get("/api/meta")
def metadata():
    catalog = get_catalog()
    return {k: catalog.data[k] for k in ("checkpoints", "windows", "courts", "coverage")} | {
        "today": jakarta_today().isoformat(), "catalog_created_utc": catalog.data["created_utc"],
        "coordinates": sum(c["latitude"] is not None for c in catalog.courts),
        "models": [{k: m[k] for k in ("family", "checkpoint", "window", "arm", "support")} for m in catalog.models]}


@app.get("/api/courts")
def courts(q: str = Query(default="", max_length=180)):
    query = q.casefold().strip()
    return [r for r in get_catalog().courts if query in r["court_name"].casefold()]


@app.get("/api/provinces")
def provinces():
    catalog = get_catalog()
    try:
        path = catalog.verify(catalog.data["map"]["path"], catalog.data["map"]["sha256"])
        return FileResponse(path, media_type="application/geo+json")
    except (ValueError, OSError) as error:
        raise HTTPException(503, str(error)) from error


@app.post("/api/predict")
def predict(request: PredictionRequest):
    try:
        return predictor().predict(request)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except (OSError, KeyError, StopIteration) as error:
        raise HTTPException(503, "The saved model is unavailable or does not match the catalog. Check the inference bundle.") from error


dist = APP_ROOT / "frontend/dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
