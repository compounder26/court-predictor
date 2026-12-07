"""Aggregate training support and fixed, verified artifact paths."""
from pathlib import Path
import hashlib
import importlib.metadata
import json
import sys

APP_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STUDY = APP_ROOT / "runtime"
DEFAULT_CATALOG = APP_ROOT / "data/catalog.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def asset_bindings(data: dict) -> dict[str, str]:
    """All deployment dependencies, including shared uncertainty draw shards."""
    expected = dict(data["runtime_sha256"])

    def add(path, digest):
        if path in expected and expected[path] != digest:
            raise ValueError(f"Conflicting catalog bindings: {path}")
        expected[path] = digest

    add(data["map"]["path"], data["map"]["sha256"])
    for model in data["models"]:
        for item in (model, model.get("uncertainty", {})):
            for key, digest in (("path", "sha256"), ("receipt_path", "receipt_sha256"),
                                ("coefficients_path", "coefficients_sha256")):
                if key in item:
                    add(item[key], item[digest])
            for extra in item.get("files", []):
                add(extra["path"], extra["sha256"])
    return expected

class Catalog:
    """Look up model and court metadata and verify bundle files before use."""

    def __init__(self, study_root: Path | None = None, catalog_path: Path | None = None):
        self.study_root = Path(study_root or DEFAULT_STUDY).resolve()
        self.data = json.loads((catalog_path or DEFAULT_CATALOG).read_text("utf-8"))
        if self.data.get("schema_version") != 1:
            raise ValueError("Unsupported catalog version.")
        self.courts, self.models = self.data["courts"], self.data["models"]
        self._courts = {r["court_name"]: r for r in self.courts}

    def path(self, relative: str) -> Path:
        p = (self.study_root / relative.replace("\\", "/")).resolve()
        if not p.is_relative_to(self.study_root):
            raise ValueError("Artifact path leaves the declared study.")
        return p

    def verify_runtime(self):
        for name, expected in self.data["numerical_versions"].items():
            if importlib.metadata.version(name) != expected:
                raise ValueError(f"Numerical version mismatch: {name}; expected {expected}")
        for path, expected in self.data["runtime_sha256"].items():
            self.verify(path, expected)
        code = str(self.study_root / "code")
        if code not in sys.path:
            sys.path.insert(0, code)

    def verify(self, relative: str, expected: str) -> Path:
        p = self.path(relative)
        if p.is_file() and p.stat().st_size < 1024:
            with p.open("rb") as stream:
                if stream.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
                    raise ValueError("Model files have not been downloaded. Run git lfs pull in this repository.")
        if not p.is_file() or sha256(p) != expected:
            raise ValueError(f"Artifact changed or missing: {relative}")
        return p

    def court(self, name: str) -> dict:
        if name not in self._courts:
            raise ValueError("The court was not found in the catalog.")
        return self._courts[name]

    def model(self, family: str, checkpoint: int, window: int) -> dict:
        return next(m for m in self.models if m["family"] == family and m["checkpoint"] == checkpoint
                    and m["window"] == (0 if family == "km" else window))
