# Span — court survival predictor

A small local web application for exploring the saved Indonesian court survival models. Search for a court by typing or use the map. Enter a registration date or elapsed days; the app selects the latest reached checkpoint supported for that court. It uses context only at day 0 and **context plus process only** at days 15/30/45/60, with independently tuned 30/60/90/180-day windows.

## Start from source

Requirements are Git, Python 3.12, Node.js 22.12 or later, npm and uv. Clone the
repository, then install the locked dependencies, run the source tests and build
the frontend. [uv installation](https://docs.astral.sh/uv/getting-started/installation/)

```sh
git clone https://github.com/compounder26/court-predictor.git
cd court-predictor
uv sync --locked --python 3.12
uv run --locked python -B -m pytest -m "not deployment"
npm ci --prefix frontend
npm test --prefix frontend
npm run build --prefix frontend
```

On Windows PowerShell, use `npm.cmd` if script execution policy blocks `npm`.

To explore the API from a source-only checkout, start FastAPI directly and open [the interactive API documentation](http://127.0.0.1:8765/docs).

```powershell
uv run --locked uvicorn backend.main:app --host 127.0.0.1 --port 8765 --no-access-log
```

`/api/health` reports the server clock. Map, court metadata and prediction routes require the matching inference bundle. The public research code and aggregate filing counts are in the [companion study repository](https://github.com/compounder26/indonesian-court-survival).

## Run a deployment with the frozen models

Use an authorized deployment checkout that supplies `data/catalog.json` and `runtime/`. In a Git LFS checkout, run `git lfs install` and `git lfs pull` to retrieve the model objects. On Windows run `.\start.ps1`, then open [http://127.0.0.1:8765](http://127.0.0.1:8765). The launcher installs dependencies and builds the frontend if needed. Use `.\start.ps1 -Build` to rebuild or `.\start.ps1 -Port 8766` to change ports.

On macOS or Linux, run the dependency and build commands above, then `uv run --locked python -B scripts/run.py`. Compatible numerical wheels are required for the target platform. This checkout was verified on Windows.

Runtime makes no external requests for maps or predictions and does not store form submissions. The worked examples use fictional process values.

### Inference bundle

The frozen deployment bundle occupies **9.83 GB** (about 9.16 GiB). It contains all 65 original point estimators, fitted encoders, prepared confidence interval state, coefficient tables, provenance receipts, province boundaries and pinned inference modules. With the bundle installed, startup and prediction only read files inside the deployment checkout. The first request for a forest fit loads its saved state. Repeated requests reuse it in memory. See [measured request times](docs/implementation.md#observed-request-times).

Check the deployment files without fitting:

```powershell
uv run --frozen python -B scripts/check_runtime.py --hashes
```

The bundle is generated from the canonical study implementation, preserving original fitted bytes and module paths. `runtime/manifest.json` binds every required deployment file. The launcher checks numerical versions, required files and inference source. The API verifies individual model and interval artifacts before loading them. Use a bundle from its trusted distributor. Joblib deserializes Python objects and the hashes alone do not establish trust in an unknown bundle. `scripts/bundle_runtime.py --source-study PATH` refreshes the distribution from verified saved assets without fitting.

`data/catalog.json` is an aggregate-only projection of the retained training cases: 614/394/385/376/372 courts at checkpoints 0/15/30/45/60. Aliased encoded court coefficients do not remove a court from coverage. Final train-plus-validation fitting membership can be slightly larger; the map deliberately follows retained **training** membership. Case classifications are restricted to those observed for the selected court/checkpoint. All 928 national roster institutions remain searchable.

The catalog currently exposes 20 Coxnet models, 20 forests, 20 exploratory log-logistic AFT models and five shared KM references. KM is a pooled development reference, not an individualized process prediction. No context-only positive-checkpoint models are exposed.

## Coordinate research

The original enriched roster supplied 858 usable locations. The deployment's coordinate evidence overlay supplies the remaining 70 office markers, for **928 institutions**. `data/coordinate_additions.json` records the sources, relocations and evidence quality for the individual additions. Twelve additions use a third-party office marker corroborated by an official address. Five use Google Maps listings without independent official-address confirmation.

The five Google Maps additions are Dilmil V-18 Kendari, Dilmil V-21 Manokwari, Dilmilti IV Balikpapan, Dilmilti V Makassar, and PT Papua Barat. The Manokwari pin is a provisional office marker inferred from proximity to the formerly published High Court location. The competing listing is recorded in the deployment evidence. Markers represent approximate office locations.

To deliberately refresh aggregate metadata from the existing prepared data, without fitting:

```powershell
uv run --locked python -B scripts/export_catalog.py --source-study "<study directory>" --court-roster "<roster JSON>"
```

This maintainer-only exporter still needs the original study and national roster; it is not called by startup or prediction. It prefers hash-verified retained checkpoint cache projections; if absent, it reads already prepared Parquet through the existing read-only helpers. The national roster is at the workspace's `data/registry/court_metadata_enrichment/court_metadata_enriched.json`. Do not regenerate a catalog merely to suppress changed-model/hash errors; investigate their cause.

## Scientific boundaries

- Inputs at a positive checkpoint must describe information through the end of that Jakarta calendar day. For a case aged 47 days with checkpoint 45, enter day-45 values, not today's totals. A checkpoint model already predicts remaining time; it is not conditioned a second time.
- Six non-stage process fields are required. Judge count and administrative first-hearing setting delay can be unknown; observed zero remains distinct from missing. Hearing entries/days are administrative proxies, not verified sessions held.
- Curves and median summaries use the selected window's saved estimator. Unsupported targets are unavailable; no silent window truncation, extrapolated flat tails, arbitrary-day model or automatic fallback estimator is used.
- Median means the first supported residual day at which the estimated survival curve reaches 50%. It can be unavailable within the chosen window. Dates refer to the selected checkpoint, not necessarily today.
- **All 65 served estimators have prepared confidence interval state.** For supported inputs, the app shows approximate 95% intervals for daily survival probabilities, judgment probability by the selected window, and the estimated median. An endpoint beyond the window stays explicit. These intervals describe uncertainty in the model estimates; individual judgment dates can fall outside them. The original point fits are unchanged and the app performs no fitting during use. See [docs/design.md](docs/design.md) for assumptions and support limits.
- Cox hazard ratios are descriptive associations with the actual encoded units/reference categories. Numeric amounts are fitting-scaled log1p values. Approximate near-ridge coefficient intervals omit tuning and court clustering; substantial L1 models do not receive those intervals. AFT reports time ratios instead; forests/KM have no Cox hazard ratios.
- The 2026 research cohort uses reconstructed retrospective histories and future-dependent membership evidence. The app never requests or invents future outcomes/stage values to reproduce that selection. Prospective information availability and performance in a new calendar period remain unvalidated.

## Development and checks

The deployment test suite needs the installed bundle and the private checkout's saved prediction fixtures.

```powershell
uv run --frozen python -B -m pytest
npm run dev --prefix frontend
```

Vite proxies `/api` to port 8765 by default. If you start the API on another
port, set `COURT_PREDICTOR_PORT` to that port before running Vite. The deployment
suite compares all 65 saved estimators against predictions for synthetic
profiles. The source suite covers input boundaries, catalog path handling,
bundle preparation, uncertainty gating and API responses in a source-only
checkout. Pytest uses the ignored `.pytest-tmp/` directory for test fixtures.

| Path | Contents |
| --- | --- |
| `backend/` | FastAPI routes, checkpoint validation, catalog lookup, inference, and coefficient and interval responses |
| `frontend/` | React form, results, and Leaflet coverage map |
| `scripts/` | Local launcher, integrity checks, and maintainer exports |
| `tests/` | Source tests and optional deployment checks |
| `docs/` | UML prediction sequence, model scope and release verification |

Interface instructions are English. Court titles and case classifications retain the requested Indonesian source wording; selecting a display name submits the original model category.

## Prepare a source release

Generate a ZIP from the explicit source file list. The optional destination must name a new file.

```powershell
uv run --frozen python -B scripts/export_source.py
```

The ZIP is written to `.cache/court-predictor-source.zip` by default. It contains application code, dependency locks, documentation and source tests. The fitted deployment, data directory, saved-prediction fixtures, credentials, caches and Git history stay out of the export. Start a public repository with the extracted source and fresh Git history. See the [architecture and deployment design](docs/design.md) and [release checks](docs/implementation.md).

The [MIT license](LICENSE) covers the application source and documentation in the ZIP. Fitted models, source case data and other deployment assets are distributed separately under their applicable terms.
