import json
from types import SimpleNamespace

import joblib
import pytest

import model_service
from app import create_app
from model_service import ARTIFACT_NAME, ModelService


def edit_json(path, change):
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def forbid_load(*args, **kwargs):
    pytest.fail("joblib.load não pode ser chamado")


def test_release_loads():
    service = ModelService()
    assert service.ready
    assert service.model_version == "1.0.0"


def test_tampered_artifact_is_never_deserialized(model_dir, monkeypatch):
    with (model_dir / ARTIFACT_NAME).open("ab") as artifact:
        artifact.write(b"x")
    monkeypatch.setattr(joblib, "load", forbid_load)
    assert not ModelService(model_dir).ready


def test_missing_artifact(model_dir):
    (model_dir / ARTIFACT_NAME).unlink()
    service = ModelService(model_dir)
    assert not service.ready
    assert service.model_version == "1.0.0"


def test_divergent_metadata_version(model_dir, monkeypatch):
    edit_json(model_dir / "model_metadata.json", lambda data: data.update(model_version="2.0.0"))
    monkeypatch.setattr(joblib, "load", forbid_load)
    service = ModelService(model_dir)
    assert not service.ready
    assert service.model_version is None


def test_divergent_dependency_version(model_dir, monkeypatch):
    edit_json(model_dir / "model_metadata.json", lambda data: data.update(numpy_version="1.0.0"))
    monkeypatch.setattr(joblib, "load", forbid_load)
    assert not ModelService(model_dir).ready


def test_load_failure(monkeypatch):
    def explode(*args, **kwargs):
        raise OSError("falha simulada")

    monkeypatch.setattr(joblib, "load", explode)
    assert not ModelService().ready


@pytest.mark.parametrize(
    "change",
    [{"feature_names_in_": ["outra"]}, {"classes_": ["p", "e"]}],
)
def test_incompatible_model(monkeypatch, change):
    real = ModelService().model
    attributes = {"feature_names_in_": real.feature_names_in_, "classes_": real.classes_, **change}
    monkeypatch.setattr(joblib, "load", lambda *args: SimpleNamespace(**attributes))
    assert not ModelService().ready


def test_loads_once_per_process(monkeypatch, payload):
    calls = []
    real_load = joblib.load

    def counting_load(*args, **kwargs):
        calls.append(1)
        return real_load(*args, **kwargs)

    monkeypatch.setattr(joblib, "load", counting_load)
    model_service.get_model_service.cache_clear()
    try:
        for _ in range(2):
            client = create_app().test_client()
            assert client.post("/predict", json=payload).status_code == 200
            assert client.post("/predict", json=payload).status_code == 200
        assert len(calls) == 1
    finally:
        model_service.get_model_service.cache_clear()
