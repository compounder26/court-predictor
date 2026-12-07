from datetime import date
import importlib
import pytest


def domain():
    assert importlib.util.find_spec("backend.domain"), "checkpoint validation and summaries are not implemented"
    return importlib.import_module("backend.domain")


def test_registration_date_and_elapsed_days_agree():
    d = domain()
    assert d.elapsed_days(registration_date=date(2026, 10, 6), as_of=date(2026, 11, 5)) == 30
    assert d.elapsed_days(days=30, as_of=date(2026, 11, 5)) == 30
    with pytest.raises(ValueError):
        d.elapsed_days(registration_date=date(2026, 11, 6), as_of=date(2026, 11, 5))
    with pytest.raises(ValueError):
        d.elapsed_days(days=-1)


def test_latest_checkpoint_requires_both_age_and_court_support():
    d = domain()
    assert d.available_checkpoints([0, 15, 30, 60], 47) == [0, 15, 30]
    assert d.available_checkpoints([0], 90) == [0]
    assert d.available_checkpoints([], 90) == []


def test_median_non_crossing_is_unavailable_not_last_day():
    d = domain()
    assert d.summarize([1, 2, 3], [.8, .5, .4])["median_days"] == 2
    result = d.summarize([1, 2, 3], [.9, .8, .7])
    assert result["median_days"] is None
    assert result["confidence_interval"]["available"] is False
    assert result["judgment_probability"] == pytest.approx(.3)
    with pytest.raises(ValueError):
        d.summarize([1, 2], [.5, .6])


def test_traffic_classification_is_normalized():
    d = domain()
    assert d.is_traffic("Pelanggaran LALU—LINTAS")
    assert not d.is_traffic("Cerai Gugat")


def test_process_validation_preserves_unknown_stages_and_observed_zero():
    d = domain()
    values = {name: 0 for name in d.REQUIRED_PROCESS}
    req = d.PredictionRequest(court_name="PA Test", checkpoint=30, elapsed_days=31, window=90,
                              process=values, as_of_checkpoint=True, pending=True)
    assert req.process["history_event_count_to_date"] == 0
    assert req.process.get("earliest_day_recorded_judge_count") is None
    for overrides in [dict(process={}), dict(checkpoint=45), dict(as_of_checkpoint=False),
                      dict(pending=False), dict(process={**values, "history_event_count_to_date": 1.5}),
                      dict(process={**values, "history_event_count_to_date": True}),
                      dict(process={**values, "all_ledger_income_idr_to_date": -1}),
                      dict(process={**values, "first_hearing_setting_delay_days": 31})]:
        payload = req.model_dump()
        payload.update(overrides)
        with pytest.raises(ValueError):
            d.PredictionRequest(**payload)
