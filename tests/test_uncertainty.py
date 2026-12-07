from types import SimpleNamespace

import pytest


def adapter(catalog):
    from backend.uncertainty import Uncertainty
    return Uncertainty(catalog)


def test_partial_release_never_exposes_one_model_intervals():
    catalog = SimpleNamespace(data={"uncertainty_release": {"status": "pilot", "expected_models": 65}}, models=[{}] * 65)
    result = adapter(catalog).predict({}, None, [.8,.4], "Court", "Type")
    assert result[0]["available"] is False
    assert result[0]["reason"] == "scientific_validation_pending"


def test_all_model_release_gate_checks_every_descriptor():
    catalog = SimpleNamespace(data={"uncertainty_release": {"status": "validated", "expected_models": 65}}, models=[{}] * 65)
    with pytest.raises(ValueError, match="every"):
        adapter(catalog).predict({}, None, [.8,.4], "Court", "Type")


def test_sparse_court_returns_specific_reason_without_loading_state():
    models = [{"uncertainty": {"path": "state.joblib"}}] * 65
    catalog = SimpleNamespace(data={"uncertainty_release": {"status": "validated", "expected_models": 65,
        "court_support": {"30": {"Court": {"available": False, "reason": "too_few_calendar_blocks"}}}}}, models=models)
    result = adapter(catalog).predict({"checkpoint": 30}, None, [.8,.4], "Court", "Type")
    assert result[0] == {"available": False, "reason": "too_few_calendar_blocks"}


def test_runtime_bindings_include_uncertainty_receipts_and_shards():
    from backend.catalog import asset_bindings
    data = {"runtime_sha256": {}, "map": {"path":"map.json","sha256":"map"}, "models":[{
        "path":"point.joblib","sha256":"point", "receipt_path":"point.json","receipt_sha256":"receipt",
        "uncertainty":{"path":"ci.joblib","sha256":"ci", "receipt_path":"ci.json","receipt_sha256":"ci-receipt",
                       "files":[{"path":"draw.joblib","sha256":"draw"}]}}]}
    bindings = asset_bindings(data)
    assert bindings["ci.json"] == "ci-receipt"
    assert bindings["draw.joblib"] == "draw"
    data["models"][0]["uncertainty"]["files"].append({"path":"point.joblib","sha256":"different"})
    with pytest.raises(ValueError, match="Conflicting"):
        asset_bindings(data)


@pytest.mark.deployment
def test_published_state_is_loaded_without_fitting_and_cached_binding_is_rechecked(tmp_path, monkeypatch):
    import joblib
    import json
    import numpy as np
    import sys
    from backend.catalog import APP_ROOT, sha256
    # In a deployed clone this is the bundled canonical scientific module.
    monkeypatch.syspath_prepend(str(APP_ROOT / "runtime/code"))
    sys.modules.pop('court_survival.uncertainty.inference', None)
    state_path, receipt_path = tmp_path / 'ci.joblib', tmp_path / 'ci.json'
    state = dict(kind='km', times=[1,2,3], validated=True, point_model_sha256=['point-a'],
        replicates_required=199, survival_draws=np.tile([.8,.6,.4], (199,1)),
        band_method='simultaneous_daily_grid')
    joblib.dump(state,state_path)
    receipt_path.write_text(json.dumps(dict(status='validated',point_model_sha256=['point-a'],
                                          state_sha256=sha256(state_path))))
    artifact = dict(path='ci.joblib',sha256=sha256(state_path),receipt_path='ci.json',receipt_sha256=sha256(receipt_path))
    model = dict(family='km',checkpoint=0,sha256='point-a',uncertainty=artifact)
    def verify(path, digest):
        target = tmp_path/path
        assert sha256(target)==digest
        return target
    catalog = SimpleNamespace(data={'uncertainty_release':{'status':'validated','expected_models':1}},
                              models=[model],verify=verify)
    subject=adapter(catalog)
    summary,lo,hi=subject.predict(model,None,[.8,.6,.4],'Court','Type')
    assert summary['available'] and summary['band_method']=='simultaneous_daily_grid'
    assert summary['coverage_claim']=='pointwise_survival_and_median'
    assert summary['joint_coverage_supported'] is False
    assert lo==[0.,0.,0.] and hi==[1.,1.,1.]
    assert len(subject.cache)==1
    with pytest.raises(ValueError,match='Cached uncertainty'):
        subject.predict(dict(model,sha256='point-b'),None,[.8,.6,.4],'Court','Type')


def test_export_rejects_changed_producer_before_copy(tmp_path):
    import hashlib
    import importlib.metadata
    import json
    from backend.catalog import sha256
    from scripts.export_uncertainty import verify_release_provenance
    (tmp_path/'config').mkdir()
    source=tmp_path/'inference.py';source.write_text('original')
    config=tmp_path/'config/uncertainty.json';config.write_text('{}')
    bindings={'inference.py':sha256(source),'config/uncertainty.json':sha256(config)}
    manifest={'files':bindings,'versions':{'numpy':importlib.metadata.version('numpy')}}
    release={'producer_manifest':manifest,'config_sha256':sha256(config),
             'producer_sha256':hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()}
    verify_release_provenance(tmp_path,release,bindings)
    source.write_text('changed')
    with pytest.raises(ValueError,match='changed after validation'):
        verify_release_provenance(tmp_path,release,bindings)
    with pytest.raises(ValueError,match='manifest'):
        verify_release_provenance(tmp_path,{},bindings)


def test_small_states_do_not_evict_forest_and_second_forest_replaces_first(tmp_path, monkeypatch):
    import json
    import joblib
    import numpy as np
    import sys
    from backend.catalog import sha256

    # This test exercises the adapter cache independently of the scientific implementation.
    inference = SimpleNamespace(intervals=lambda *args: ({'available': True}, np.array([.7]), np.array([.9])))
    monkeypatch.setitem(sys.modules, 'court_survival.uncertainty.inference', inference)
    models=[]
    for name, family, kind in [('first','rsf','forest'),('small','km','km'),('second','rsf','forest')]:
        state=tmp_path/(name+'.joblib')
        joblib.dump(dict(kind=kind,validated=True,point_model_sha256=[name]),state)
        receipt=tmp_path/(name+'.json')
        receipt.write_text(json.dumps(dict(status='validated',point_model_sha256=[name],state_sha256=sha256(state))))
        models.append(dict(family=family,checkpoint=0,sha256=name,uncertainty=dict(path=state.name,sha256=sha256(state),
                      receipt_path=receipt.name,receipt_sha256=sha256(receipt))))
    def verify(path,digest):
        target=tmp_path/path
        assert sha256(target)==digest
        return target
    catalog=SimpleNamespace(models=models,verify=verify,data={'uncertainty_release':dict(status='validated',expected_models=3,
                        court_support={'0':{'Court':{'available':True}}})})
    subject=adapter(catalog)
    for model in models[:2]: subject.predict(model,None,[.8],'Court','Type')
    assert list(subject.cache)==['first.joblib','small.joblib']
    subject.predict(models[0],None,[.8],'Court','Type')
    assert list(subject.cache)==['small.joblib','first.joblib']
    subject.predict(models[2],None,[.8],'Court','Type')
    assert list(subject.cache)==['small.joblib','second.joblib']


def test_full_export_bundles_hash_bound_operating_evidence_and_rejects_change(tmp_path):
    import hashlib
    import importlib.metadata
    import json
    from backend.catalog import sha256
    from scripts.export_uncertainty import prepare
    source=tmp_path/'code/court_survival/uncertainty';source.mkdir(parents=True)
    (source/'inference.py').write_text('synthetic source')
    (tmp_path/'config').mkdir();(tmp_path/'config/uncertainty.json').write_text('{}')
    out=tmp_path/'outputs/expanded_pooled/uncertainty';out.mkdir(parents=True)
    report=out/'simulation.json';report.write_text('{"synthetic":true}')
    paths=['code/court_survival/uncertainty/inference.py','config/uncertainty.json']
    manifest={'files':{p:sha256(tmp_path/p) for p in paths},'versions':{'numpy':importlib.metadata.version('numpy')}}
    model={'family':'km','checkpoint':0,'window':0,'sha256':'point'}
    release=dict(status='validated',release_validation=True,expected_models=1,
        producer_manifest=manifest,producer_sha256=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest(),
        config_sha256=sha256(tmp_path/'config/uncertainty.json'),court_support={},confidence_level=.95,
        operating_checks_path=report.relative_to(tmp_path).as_posix(),operating_checks_sha256=sha256(report),
        scientific_status='synthetic_test',validation_scope='test_only',
        coverage_claim='pointwise_survival_and_median',joint_coverage_supported=False,
        models=[dict(model,point_sha256='point',uncertainty={'path':'ci.joblib'})])
    (out/'release.json').write_text(json.dumps(release))
    current={'runtime_sha256':{},'models':[model]}
    exported=prepare(current,tmp_path)
    assert exported['runtime_sha256'][release['operating_checks_path']]==sha256(report)
    assert exported['models'][0]['uncertainty']=={'path':'ci.joblib'}
    assert 'uncertainty' not in current['models'][0]
    report.write_text('changed')
    with pytest.raises(ValueError,match='operating-check report changed'):
        prepare(current,tmp_path)
