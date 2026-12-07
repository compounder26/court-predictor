import json

import pytest

from backend.catalog import Catalog


@pytest.fixture
def sample_catalog(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps({"schema_version": 1, "courts": [], "models": []}), encoding="utf-8")
    return Catalog(study_root=tmp_path / "runtime", catalog_path=path)
