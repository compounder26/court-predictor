"""Vendor the pinned inference assets, never training rows or regenerated fits.

This is a maintainer command. Running the packaged application never needs the
source study. Files retain their original paths and bytes for joblib compatibility.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.catalog import APP_ROOT, sha256, asset_bindings

SOURCE_STUDY = APP_ROOT.parent / "research/studies/survival-2026-prediction"
SUPPORT_MODULES = (
    "code/court_survival/__init__.py",
    "code/court_survival/pooled/__init__.py",
    "code/court_survival/pooled/diagnostics.py",
    "code/court_survival/parametric/__init__.py",
)


def bundle(source: Path, destination: Path, catalog: dict) -> dict:
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or source.is_relative_to(destination):
        raise ValueError("Bundle destination must not contain or replace the source study.")
    expected = asset_bindings(catalog)
    # Validate every source first; a bad study must not create a partial bundle.
    for relative, digest in expected.items():
        path = (source / relative).resolve()
        if not path.is_relative_to(source) or Path(relative).is_absolute():
            raise ValueError(f"Artifact path leaves source: {relative}")
        if not path.is_file() or sha256(path) != digest:
            raise ValueError(f"Source changed or missing: {relative}")
    for relative in SUPPORT_MODULES:
        path = source / relative
        expected[relative] = sha256(path)
    files = {}
    for relative, digest in sorted(expected.items()):
        path, target = source / relative, (destination / relative).resolve()
        if not target.is_relative_to(destination):
            raise ValueError(f"Artifact path leaves destination: {relative}")
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or sha256(target) != digest:
            shutil.copyfile(path, target)
        if sha256(target) != digest:
            raise ValueError(f"Bundle copy changed: {relative}")
        files[relative] = {"sha256": digest, "bytes": target.stat().st_size}
    manifest = {"schema_version": 1, "purpose": "pinned inference distribution; no source case records",
                "models": len(catalog["models"]), "numerical_versions": catalog.get("numerical_versions", {}),
                "files": files}
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-study", type=Path, default=SOURCE_STUDY)
    args = parser.parse_args()
    catalog = json.loads((APP_ROOT / "data/catalog.json").read_text("utf-8"))
    result = bundle(args.source_study, APP_ROOT / "runtime", catalog)
    print(json.dumps({"models": result["models"], "files": len(result["files"]),
                      "bytes": sum(v["bytes"] for v in result["files"].values())}))
