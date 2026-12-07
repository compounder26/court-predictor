"""Check the repository-local inference bundle without fitting or study access."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.catalog import Catalog, asset_bindings


def check(catalog=None, *, hashes=False):
    if catalog is None:
        try:
            catalog = Catalog()
        except FileNotFoundError as error:
            raise ValueError("The court catalog is missing. Install the matching inference bundle beside the application source.") from error
    manifest_path = catalog.study_root / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError("The runtime manifest is missing. Install the matching inference bundle beside the application source.")
    manifest = json.loads(manifest_path.read_text("utf-8"))
    if manifest.get("schema_version") != 1 or manifest.get("models") != len(catalog.models):
        raise ValueError("The runtime manifest does not match the model catalog.")
    required = asset_bindings(catalog.data)
    for relative, digest in required.items():
        if manifest["files"].get(relative, {}).get("sha256") != digest:
            raise ValueError(f"The runtime manifest does not bind catalog asset: {relative}")
    for relative, record in manifest["files"].items():
        path = catalog.path(relative)
        if not path.is_file() or path.stat().st_size != record["bytes"]:
            raise ValueError(f"Runtime file missing or incomplete: {relative}. Run git lfs pull.")
        if hashes or relative.startswith("code/"):
            catalog.verify(relative, record["sha256"])
    catalog.verify_runtime()
    return {"models": len(catalog.models), "files": len(manifest["files"]), "hashes_checked": hashes,
            "uncertainty_status": catalog.data.get("uncertainty_release", {}).get("status", "unavailable")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hashes", action="store_true", help="Hash all model assets, not just source modules.")
    args = parser.parse_args()
    try:
        print(json.dumps(check(hashes=args.hashes)))
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
