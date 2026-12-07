# Application design

This is a small local, single-page research application. FastAPI serves the prediction API and the built React/TypeScript interface. Leaflet draws the bundled province boundaries and court locations; Recharts displays survival predictions. Ordinary CSS, no database, authentication service, background queue or cloud dependency is needed to use it.

## Prediction flow

```mermaid
sequenceDiagram
    actor Reader
    participant UI as React interface
    participant API as FastAPI routes
    participant Catalog as Catalog
    participant Predictor as Predictor
    participant Intervals as Uncertainty
    participant Bundle as Frozen inference bundle

    Reader->>UI: Open application
    UI->>API: GET /api/meta and GET /api/provinces
    API->>Catalog: Read court coverage and verify map binding
    Catalog->>Bundle: Read catalog or verify map bytes
    API-->>UI: Catalog and province map responses
    Reader->>UI: Select court, checkpoint, and case inputs
    UI->>API: POST /api/predict
    Note over API: PredictionRequest validates the profile
    API->>Predictor: predict(request)
    Predictor->>Catalog: Resolve model and verify artifact bindings
    Predictor->>Bundle: Load verified estimator on cache miss
    Predictor->>Predictor: Encode profile and evaluate daily survival
    Predictor->>Intervals: Compute bounds for the selected fit
    Intervals->>Catalog: Verify state and receipt on cache miss
    Catalog->>Bundle: Hash files before deserialization
    Intervals-->>Predictor: Bounds or an availability reason
    Predictor-->>API: Curve, summary, effects, and support
    API-->>UI: Prediction response
    UI-->>Reader: Survival chart and judgment-time summary
```

The interface selects from days 0, 15, 30, 45 and 60 using the case age and the selected court's retained training coverage. The server verifies that the court, case classification and window are supported. Day 0 uses registration context. Later checkpoints use context and process information observed through that day. Unknown stage values retain the original model encoding. Each request uses its selected saved estimator.

The 65 descriptors cover 20 Coxnet, 20 survival forests, 20 exploratory log-logistic AFT models and five pooled Kaplan–Meier references. Windows are 30, 60, 90 and 180 days. The API returns survival probabilities, judgment probability by the chosen horizon and the first supported integer day when survival reaches 50%. Where applicable, `backend/effects.py` labels Cox hazard ratios and AFT time ratios in their fitted units. A median that fails to cross within the window is reported as beyond that window.

The map displays office markers for 928 institutions. Green markers follow checkpoint-specific training coverage. The interface sends original Indonesian model categories even when it formats a label for display.

## Inference bundle

The launcher binds to loopback. A deployment uses the built frontend, `data/catalog.json` and pinned assets under `runtime/`. Runtime makes no external map or prediction requests and stores no submitted form entries. A source-only checkout can serve the API schema and health route. Catalog-dependent routes return HTTP 503 when the catalog is unavailable.

The canonical scientific implementation stays in the study's `code/court_survival/` package. `scripts/bundle_runtime.py` makes a byte-identical, hash-bound distribution; it does not maintain a second scientific implementation. Manifest/catalog hashes bind the model, encoder, receipt, coefficient table and inference source. Reproduction/export tools are explicit maintainer commands and may require the original research data; startup never calls them. `scripts/check_runtime.py --hashes` verifies deployed assets.

## Supplementary uncertainty

The user authorized implementation of statistical confidence intervals across every served model from the first released uncertainty bundle. This changes neither the original point fits nor the held-out results. Offline supplementary fitting, validation and provenance belong to one canonical `uncertainty/` package, `config/uncertainty.json` and `outputs/expanded_pooled/uncertainty/` directory in the study.

The declared estimands are pointwise model-based survival probabilities and the horizon-coarsened median for the retrospective retained development population. There is no 95% simultaneous guarantee across an entire curve, windows, models or profiles. Frozen encoding, named courts and selected settings are conditioned on. Tuning, preprocessing estimation, selection uncertainty, regularization bias, prospective transport and arbitrary dependence are outside the claim. A confidence interval for the estimated median is not a prediction interval for an individual judgment date.

Seven-day filing blocks are resampled within named court. Cox, forests and KM use deterministic positive fractional block weights normalized to preserve court counts. AFT uses ordinary whole-block resampling with replacement; repeated blocks retain their frequency and its sample sizes can vary. Observed singleton-court strata are held fixed, which conditions on their observed contribution rather than estimating zero population variance. Near-ridge Cox uses the joint coefficient/Breslow baseline block influence, including coefficient-baseline and cross-time covariance. Substantial-L1 Cox uses supplementary weighted Breslow refits at the original selected penalty; native fits remain unchanged. AFT jointly refits scale, shape and coefficients at the original penalty. Its candidate bootstrap-t intervals studentize logit survival using within-court block score variation, unioned with the frozen point fit’s information-Wald interval. Equilibrated Hessian solves retain weak-information directions; only verified structural location-design null directions are removed when the original penalty is zero. Those null bases are retained, and an unidentifiable query is explicitly uninformative. Signed covariance factors avoid cancellation in the original coefficient coordinates. The saved point parameters are never refitted or replaced. KM recomputes the weighted product-limit curve. Forests refit with the saved settings and are exported as exact compact tree/leaf survival state. Truly identical fitted estimators share supplementary state only after encoder, input, coefficients/tree structure, baseline and settings match.

For Cox, forests and KM, the uncertainty construction unions max-standardized bounds with an unstudentized survival-probability sup-norm band on the displayed daily grid, with 199 resamples or 1999 Gaussian-process calibration draws. Cox Gaussian log-hazard draws are transformed nonlinearly to survival; no nonmonotone process draw is discarded. The max-calibrated candidate bands are intersected with the known monotone survival shape; their resulting daily coverage is checked directly. AFT’s separately studentized marginal bounds are instead widened outward for monotonicity, preserving every input interval. Empirically zero variance at positive times receives a vacuous bound, not artificial certainty. Median limits invert the band and retain unbounded endpoints. Fewer than30 development cases or8 observed filing blocks triggers a court-information guard; these cutoffs do not themselves establish coverage.

Before release, known-truth simulations separately check independent and within-court filing-week dependence, reference and zero-effect court profiles, daily marginal and endpoint probability coverage, finite/beyond-horizon median coverage and fitting failures at 30/60/90/180 days. Each prefix recalculates its own critical values. Joint coverage remains a diagnostic. Earlier pointwise undercoverage, the failed frozen joint-coverage confirmation and the subsequent AFT scalar undercoverage are retained in the single scientific receipt. The pointwise/median claim is an explicit post-examination amendment requiring fresh confirmation before release. The release gate binds current source/configuration and every point-model hash; it cannot expose a partially prepared family or promote a pilot to a production release.

Preparation is resumable and bounded to four workers, 16 GiB process memory and a 10 GiB fitting-artifact cap. The deployed copy and Git LFS cache require additional storage. The initial90-minute pilot and measured per-fit costs inform the longer production run. Scientific validation and all required successful draws must finish before `release.py` can mark state valid. `scripts/export_uncertainty.py` then verifies and packages all65 bindings. Runtime loads the saved uncertainty state and performs no fitting. First-load costs and warmed prediction latency must be measured before deployment; compact forest state is the main memory/startup cost.

## Verification and delivery

Meaningful checks cover frozen prediction parity for all65 descriptors, input/checkpoint boundaries, artifact tampering, all-model interval gating, complete deployed asset bindings, numerical inference identities, convergence checks and known-truth coverage. Frontend checks cover interval wording, uninformative bounds, unbounded limits and the production build. A relocated-copy check with source-study access denied establishes portability separately from scientific validity.

The deployment repository contains the model bundle in Git history. Publish source from the [allowlisted export](../README.md#prepare-a-source-release) in a fresh repository.

The bootstrap-t pivot follows the standard studentized-bootstrap inversion described in [Carnegie Mellon’s bootstrap notes](https://stat.cmu.edu/~ryantibs/advmethods/notes/bootstrap.pdf). Its use here, the block dependence model and the additional information-Wald union require the project-specific operating checks; the reference alone does not validate coverage.

## AFT envelope correction

The studentized/information-only AFT candidate completed its independent100-dataset check without fitting failures, but undercovered for the independent court-contrast profile (87–90% at affected daily probabilities). Earlier curve-calibrated AFT bounds had a different weak profile. Replacing one construction with the other loses an existing safeguard. The correction unions the existing studentized-logit/information-Wald interval with the existing standardized/probability-supremum survival band, using the same199 complete resamples. It retains both intervals at every time, then widens outward for monotonicity. It adds neither arbitrary scale inflation nor online fitting. This is a conservative model-based envelope, not a new claim of exact population or simultaneous coverage.

Both single-construction alternatives have observed failures, so the envelope is chosen over replacing one again. Every previous failure remains in the canonical receipt. Method/source/config pins change and independent confirmation uses new seeds, the same censoring law, four windows, two dependence scenarios, both AFT penalties, all other model methods, and the unchanged coverage/completeness/informativeness gates. The point estimators, their selected penalties and their source inputs remain unchanged.
