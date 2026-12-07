"""Publish completed supplementary uncertainty, or distribute candidate code only.

This explicit maintainer export never fits, grants scientific validation or
changes the original point-model bindings. Normal startup does not call it.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.catalog import APP_ROOT, sha256
from scripts.bundle_runtime import SOURCE_STUDY, bundle


def verify_release_provenance(study, release, bindings):
    """Reject stale validated state before copying any replacement code."""
    manifest = release.get("producer_manifest", {})
    files, versions = manifest.get("files", {}), manifest.get("versions", {})
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    if (not files or not versions or not set(bindings) <= files.keys()
            or digest != release.get("producer_sha256")):
        raise ValueError("Uncertainty release lacks a matching complete producer manifest")
    if release.get("config_sha256") != sha256(study / "config/uncertainty.json"):
        raise ValueError("Uncertainty configuration changed after validation")
    for relative, expected in files.items():
        path = (study / relative).resolve()
        if not path.is_relative_to(study) or not path.is_file() or sha256(path) != expected:
            raise ValueError(f"Uncertainty producer changed after validation: {relative}")
    for package, expected in versions.items():
        if importlib.metadata.version(package) != expected:
            raise ValueError(f"Uncertainty numerical version changed: {package}")


def prepare(catalog, study, *, code_only=False):
    # Copy the dictionary so a rejected release cannot half-update its caller.
    result = json.loads(json.dumps(catalog))
    study = Path(study).resolve()
    source = study / "code/court_survival/uncertainty"
    bindings = {p.relative_to(study).as_posix(): sha256(p) for p in sorted(source.glob("*.py"))}
    bindings["config/uncertainty.json"] = sha256(study / "config/uncertainty.json")
    old = result.get("uncertainty_release", {})
    if code_only and old.get("status") == "validated" and any(result["runtime_sha256"].get(p) != h for p,h in bindings.items()):
        raise ValueError("Published interval code changed; refresh scientific validation before replacing it")
    result["runtime_sha256"].update(bindings)
    if code_only:
        result.setdefault("uncertainty_release", {"status": "scientific_validation_pending", "expected_models": len(result["models"])})
        return result
    path = study / "outputs/expanded_pooled/uncertainty/release.json"
    release = json.loads(path.read_text("utf-8"))
    if release.get("status") != "validated" or not release.get("release_validation"):
        raise ValueError("The scientific uncertainty release has not passed validation")
    verify_release_provenance(study, release, bindings)
    report_relative, report_digest = release["operating_checks_path"], release["operating_checks_sha256"]
    report_path = (study / report_relative).resolve()
    if not report_path.is_relative_to(study) or sha256(report_path) != report_digest:
        raise ValueError("Uncertainty operating-check report changed after validation")
    result["runtime_sha256"][report_relative] = report_digest
    lookup = {(m["family"], m["checkpoint"], m["window"]): m for m in release["models"]}
    if len(lookup) != len(result["models"]) or release.get("expected_models") != len(result["models"]):
        raise ValueError("The interval release must cover every served model")
    for model in result["models"]:
        item = lookup[(model["family"], model["checkpoint"], model["window"])]
        if item["point_sha256"] != model["sha256"]:
            raise ValueError("Uncertainty release refers to a different point model")
        model["uncertainty"] = item["uncertainty"]
    result["uncertainty_release"] = {k: release[k] for k in
        ("status", "expected_models", "court_support", "confidence_level", "producer_sha256",
         "scientific_status", "validation_scope", "operating_checks_path", "operating_checks_sha256",
         "coverage_claim", "joint_coverage_supported")}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-study", type=Path, default=SOURCE_STUDY)
    parser.add_argument("--code-only", action="store_true", help="Distribute candidate modules; keep intervals unavailable")
    args = parser.parse_args()
    destination = APP_ROOT / "data/catalog.json"
    current = json.loads(destination.read_text("utf-8"))
    updated = prepare(current, args.source_study, code_only=args.code_only)
    # Source and copied assets must verify before the active catalog changes.
    manifest = bundle(args.source_study, APP_ROOT / "runtime", updated)
    destination.write_text(json.dumps(updated, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(json.dumps({"interval_status": updated["uncertainty_release"]["status"], "bundled_files": len(manifest["files"])}))
