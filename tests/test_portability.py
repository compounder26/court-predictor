"""The deployed app must not depend on its author's research checkout."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from backend.catalog import APP_ROOT, Catalog, asset_bindings


@pytest.mark.deployment
def test_default_runtime_is_inside_repository_and_ignores_old_external_override(monkeypatch):
    monkeypatch.setenv("COURT_STUDY_ROOT", str(APP_ROOT.parent / "missing-study"))
    assert Catalog().study_root == (APP_ROOT / "runtime").resolve()


@pytest.mark.deployment
def test_bundle_has_all_catalog_assets_and_no_source_case_data():
    catalog = Catalog()
    manifest = json.loads((catalog.study_root / "manifest.json").read_text("utf-8"))
    required = set(asset_bindings(catalog.data))
    assert required <= manifest["files"].keys()
    assert len(catalog.models) == 65
    for relative, record in manifest["files"].items():
        path = catalog.path(relative)
        assert path.is_file() and path.stat().st_size == record["bytes"]
        assert path.suffix not in {".sqlite", ".parquet", ".npz"}
        assert not path.is_symlink()


def test_bundle_builder_rejects_changed_source_before_copying(tmp_path):
    from scripts.bundle_runtime import bundle
    source, destination = tmp_path / "source", tmp_path / "bundle"
    source.mkdir()
    (source / "model.joblib").write_bytes(b"changed")
    manifest = {"runtime_sha256": {}, "map": {"path": "model.joblib", "sha256": "0" * 64}, "models": []}
    with pytest.raises(ValueError, match="changed"):
        bundle(source, destination, manifest)
    assert not destination.exists()


def test_bundle_builder_rejects_paths_outside_source(tmp_path):
    from scripts.bundle_runtime import bundle
    manifest = {"runtime_sha256": {}, "map": {"path": "../outside", "sha256": "0" * 64}, "models": []}
    with pytest.raises(ValueError, match="leaves"):
        bundle(tmp_path, tmp_path / "bundle", manifest)


def test_lfs_pointer_has_actionable_error(sample_catalog):
    sample_catalog.study_root.mkdir()
    path = sample_catalog.study_root / "model.joblib"
    path.write_bytes(b"version https://git-lfs.github.com/spec/v1\noid sha256:123\nsize 999\n")
    with pytest.raises(ValueError, match="git lfs pull"):
        sample_catalog.verify("model.joblib", "0" * 64)


@pytest.mark.deployment
@pytest.mark.skipif(not shutil.which("git") or not (APP_ROOT / ".git").exists(), reason="Git checkout required")
def test_git_preserves_hash_bound_text_bytes_even_with_autocrlf():
    catalog = Catalog()
    manifest = json.loads((catalog.study_root / "manifest.json").read_text("utf-8"))
    # A Windows/Linux clone must not alter any hash-bound source/receipt/map bytes.
    paths = ["runtime/" + relative for relative in manifest["files"] if not relative.endswith(".joblib")]
    payload = ("\n".join(paths) + "\n").encode("utf-8")
    # Actual file paths supply each conversion context. Batch the same complete
    # inventory so verification needs two Git processes on every platform.
    raw = subprocess.check_output(["git", "hash-object", "--no-filters", "--stdin-paths"],
        input=payload, cwd=APP_ROOT, timeout=90).splitlines()
    filtered = subprocess.check_output(["git", "-c", "core.autocrlf=true", "hash-object", "--stdin-paths"],
        input=payload, cwd=APP_ROOT, timeout=90).splitlines()
    assert len(raw) == len(filtered) == len(paths)
    assert filtered == raw, "Git would change pinned runtime bytes"
