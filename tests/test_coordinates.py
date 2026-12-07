import importlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from backend.catalog import Catalog, sha256


def test_coordinate_overlay_requires_evidence_and_never_replaces_original_points():
    assert importlib.util.find_spec("backend.coordinates"), "coordinate evidence validation is not implemented"
    apply = importlib.import_module("backend.coordinates").apply_additions
    court = {"Court": {"latitude":None,"longitude":None}}
    row = {"court_name":"Court","latitude":-6.2,"longitude":106.8,"status":"located",
           "source_url":"https://court.go.id/contact","evidence":"Published named office marker on court contact page.",
           "basis":"official_linked_office_marker"}
    apply(court, {"institutions":[row]})
    assert court["Court"]["latitude"] == -6.2
    with pytest.raises(ValueError):
        apply(court,{"institutions":[row]})
    for invalid in [dict(row,evidence=""),dict(row,latitude=80),dict(row,status="unresolved"),dict(row,longitude=None)]:
        with pytest.raises(ValueError):
            apply({"Court":{"latitude":None,"longitude":None}},{"institutions":[invalid]})


@pytest.mark.deployment
def test_all_missing_institutions_have_a_research_outcome():
    p=Path(__file__).resolve().parents[1]/"data/coordinate_additions.json"
    assert p.is_file(), "missing-coordinate research is not yet consolidated"
    rows=json.loads(p.read_text('utf-8'))['institutions']
    assert len(rows)==len({r['court_name'] for r in rows})==70
    assert sum(r['status']=='located' for r in rows)==70
    assert all(r['latitude'] is None and r['longitude'] is None for r in rows if r['status']=='unresolved')


@pytest.mark.deployment
def test_coordinate_evidence_links_have_no_google_key_and_match_catalog():
    path = Path(__file__).resolve().parents[1] / "data/coordinate_additions.json"
    assert Catalog().data["coordinate_overlay_sha256"] == sha256(path)
    for row in json.loads(path.read_text("utf-8"))["institutions"]:
        for url in (row.get("map_url"), *row.get("attempted_sources", [])):
            if url:
                parsed = urlsplit(url)
                if parsed.hostname == "www.google.com":
                    assert "key" not in parse_qs(parsed.query)
