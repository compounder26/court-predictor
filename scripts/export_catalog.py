"""Export aggregates from verified prepared projections; never fit or open SQLite."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import csv
import importlib.metadata
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.catalog import APP_ROOT, sha256
from backend.domain import CHECKPOINTS, WINDOWS, is_traffic
from backend.coordinates import apply_additions


from scripts.bundle_runtime import SOURCE_STUDY

ROSTER_PATH = "data/registry/court_metadata_enrichment/court_metadata_enriched.json"


def export(study=SOURCE_STUDY, *, court_roster=None):
    import pandas as pd
    study = Path(study).resolve()
    if court_roster is None and len(study.parents) > 2 and study.parent.name == "studies":
        court_roster = study.parents[2] / ROSTER_PATH
    if court_roster is None or not Path(court_roster).is_file():
        raise FileNotFoundError("Pass --court-roster with the reviewed national court roster JSON.")
    registry = Path(court_roster).resolve()
    roster = json.loads(registry.read_text("utf-8"))
    out = study / "outputs/expanded_pooled"
    manifest = {"schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
                "cohort": "retained training only; PA/PN/MS; traffic excluded",
                "checkpoints": list(CHECKPOINTS), "windows": list(WINDOWS),
                "runtime_sha256": {}, "source_sha256": {ROSTER_PATH: sha256(registry)},
                "numerical_versions": {n: importlib.metadata.version(n) for n in
                    ("numpy", "scipy", "pandas", "scikit-learn", "scikit-survival", "joblib")}}
    for relative in ("runtime.py", "pooled/encoding.py", "pooled/training.py", "pooled/cox.py",
                     "parametric/models.py", "parametric/distributions.py"):
        p = study / "code/court_survival" / relative
        manifest["runtime_sha256"][p.relative_to(study).as_posix()] = sha256(p)
    courts = {}
    for row in roster:
        courts[row["court_name"]] = {k: row.get(k) for k in
            ("court_name", "court_type", "court_level", "province", "latitude", "longitude",
             "coordinates_source_url", "coordinates_basis")}
        courts[row["court_name"]].update(training={}, supported_checkpoints=[])
    for day in CHECKPOINTS:
        cached = study / f".cache/expanded-pooled/complete_case_{day}.parquet"
        receipt = study / f".cache/expanded-pooled/encoded_complete_case_{day}_context/receipt.json"
        if cached.is_file() and receipt.is_file():
            binding = json.loads(receipt.read_text("utf-8"))
            if sha256(cached) != binding["source"]["input"]:
                raise ValueError(f"Changed prepared checkpoint projection: {day}")
            frame = pd.read_parquet(cached, columns=["court_name", "court_type", "province", "court_class",
                                                     "case_classification", "partition"])
            manifest["source_sha256"][cached.relative_to(study).as_posix()] = binding["source"]["input"]
        else:
            # Read retained prepared Parquet only; allow_build remains False.
            sys.path.insert(0, str(study / "code"))
            from court_survival.pooled.checkpoints import load_checkpoint_rows
            from court_survival.pooled.training import fitted_config, select_cohort
            frame = select_cohort(load_checkpoint_rows(fitted_config(), allow_build=False)[0],
                                  "complete_case", day, fitted_config())
            for name in ("outputs/expanded_pooled/receipt.json", "data/pooled_checkpoints.receipt.json",
                         "data/predictor_availability.receipt.json"):
                manifest["source_sha256"][name] = sha256(study / name)
        frame = frame.loc[frame.partition.eq("train")]
        if frame.case_classification.map(is_traffic).any():
            raise ValueError("Traffic cases found in retained training projection")
        for (name, kind), group in frame.groupby(["court_name", "court_type"], sort=True):
            if name not in courts or courts[name]["court_type"] != kind:
                raise ValueError(f"Unmatched court identity: {name}")
            if group.province.nunique() != 1 or group.court_class.nunique() != 1:
                raise ValueError(f"Ambiguous modelling context: {name}")
            courts[name]["training"][str(day)] = {"n": len(group), "province": str(group.province.iloc[0]),
                "court_class": str(group.court_class.iloc[0]),
                "classifications": sorted(group.case_classification.dropna().unique().tolist())}
            courts[name]["supported_checkpoints"].append(day)
    overlay = APP_ROOT / "data/coordinate_additions.json"
    if overlay.is_file():
        additions = json.loads(overlay.read_text("utf-8"))
        apply_additions(courts, additions)
        manifest["coordinate_overlay_sha256"] = sha256(overlay)
    with (out / "model_inventory.csv").open(encoding="utf-8-sig", newline="") as stream:
        inventory = list(csv.DictReader(stream))
    scores = pd.read_csv(out / "scorecard.csv", keep_default_na=False)
    models = []
    for item in inventory:
        day, family, arm, window = int(item["origin_days"]), item["family"], item["arm"], int(item["tuning_window_days"])
        if family != "km" and arm != ("context" if day == 0 else "process"):
            continue
        directory = study / item["artifact"]
        receipt_path = directory / "receipt.json"
        receipt = json.loads(receipt_path.read_text("utf-8"))
        if receipt["status"] != "complete":
            raise ValueError("Incomplete saved model")
        descriptor = {"checkpoint": day, "family": family, "arm": arm, "window": window,
            "path": (directory / "model.joblib").relative_to(study).as_posix(),
            "sha256": receipt["artifacts"]["model.joblib"],
            "receipt_path": receipt_path.relative_to(study).as_posix(), "receipt_sha256": sha256(receipt_path),
            "support": {}}
        for w in WINDOWS if family == "km" else (window,):
            selected = scores.loc[(scores.origin_days == day) & (scores.family == family)
                & (scores.arm == arm) & (scores.evaluation_window_days == w)
                & (scores.tuning_window_days == (0 if family == "km" else w))]
            # KM references are repeated under window-specific scoring in some retained tables.
            if selected.empty and family == "km":
                selected = scores.loc[(scores.origin_days == day) & (scores.family == "km")
                                     & (scores.evaluation_window_days == w)]
            descriptor["support"][str(w)] = {r.evaluation_group: {
                "available": str(r.supported_ibs).lower() == "true", "reason": r.reason,
                "test_n": int(r.n)} for r in selected.itertuples()}
        coeff = directory / "full_coefficients.csv"
        if family == "cox":
            descriptor.update(coefficients_path=coeff.relative_to(study).as_posix(),
                              coefficients_sha256=receipt["artifacts"]["full_coefficients.csv"])
        models.append(descriptor)
    for day in CHECKPOINTS:
        arm = "context" if day == 0 else "process"
        directory = out / f"parametric/s{day}_{arm}/loglogistic_aft"
        receipt_path = directory / "receipt.json"
        receipt = json.loads(receipt_path.read_text("utf-8"))
        for w in WINDOWS:
            support = next(m["support"] for m in models if m["checkpoint"] == day
                           and m["family"] == "cox" and m["window"] == w)
            models.append({"checkpoint": day, "family": "loglogistic_aft", "arm": arm, "window": w,
                "path": (directory / "result.joblib").relative_to(study).as_posix(),
                "sha256": receipt["artifact_sha256"], "receipt_path": receipt_path.relative_to(study).as_posix(),
                "receipt_sha256": sha256(receipt_path), "support": support,
                "support_scope": "matched retained cohort; exploratory AFT; subgroup support inherited from primary cohort"})
    manifest["courts"] = sorted(courts.values(), key=lambda c: c["court_name"])
    manifest["models"] = models
    manifest["coverage"] = {str(s): sum(s in c["supported_checkpoints"] for c in courts.values()) for s in CHECKPOINTS}
    manifest["map"] = {"path": "data/adjudications/big_province_polygons.json",
                       "sha256": sha256(study / "data/adjudications/big_province_polygons.json")}
    if list(manifest["coverage"].values()) != [614, 394, 385, 376, 372] or len(courts) != 928:
        raise ValueError("Unexpected retained court coverage")
    destination = APP_ROOT / "data/catalog.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(manifest, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(json.dumps({"courts": len(courts), "coverage": manifest["coverage"],
                      "models": dict(Counter(m["family"] for m in models)),
                      "coordinates": sum(c["latitude"] is not None for c in courts.values())}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-study", type=Path, default=os.environ.get("COURT_STUDY_ROOT", SOURCE_STUDY))
    parser.add_argument("--court-roster", type=Path, help="Reviewed national court roster JSON")
    args = parser.parse_args()
    try:
        export(args.source_study, court_roster=args.court_roster)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
