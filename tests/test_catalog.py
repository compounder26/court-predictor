import importlib
import pytest


def catalog():
    assert importlib.util.find_spec("backend.catalog"), "retained-training catalog is not implemented"
    return importlib.import_module("backend.catalog").Catalog()


@pytest.mark.deployment
def test_catalog_keeps_national_roster_and_actual_checkpoint_membership():
    c = catalog()
    assert len(c.courts) == 928
    assert {s: sum(s in r["supported_checkpoints"] for r in c.courts) for s in [0,15,30,45,60]} == {
        0:614, 15:394, 30:385, 45:376, 60:372}
    assert all(r["latitude"] is not None for r in c.courts if r["supported_checkpoints"])
    assert all(r["court_type"] in {"PA","PN","MS"} for r in c.courts if r["supported_checkpoints"])


@pytest.mark.deployment
def test_catalog_only_exposes_requested_information_arm():
    c = catalog()
    for family in ["cox","rsf","loglogistic_aft"]:
        models = [m for m in c.models if m["family"] == family]
        assert len(models) == 20
        assert all(m["arm"] == ("context" if m["checkpoint"] == 0 else "process") for m in models)
    with pytest.raises(ValueError):
        c.court("Unknown Court")


def test_source_paths_cannot_leave_study_root(sample_catalog):
    with pytest.raises(ValueError):
        sample_catalog.path("../../outside.json")
