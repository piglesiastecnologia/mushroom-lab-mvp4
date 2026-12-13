import json

from model_service import ARTIFACT_NAME, MODEL_DIR


def test_health_ready(client_for):
    response = client_for().get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ready", "model_version": "1.0.0"}


def test_health_unavailable(client_for, model_dir):
    (model_dir / ARTIFACT_NAME).unlink()
    response = client_for(model_dir).get("/health")
    assert response.status_code == 503
    assert response.get_json() == {"status": "unavailable", "model_version": "1.0.0"}


def test_schema_matches_release(client_for):
    response = client_for().get("/schema")
    body = response.get_json()
    released = json.loads((MODEL_DIR / "input_schema.json").read_text(encoding="utf-8"))
    features = body["features"]

    assert response.status_code == 200
    assert body == released
    assert len(features) == 20
    assert sum(f["type"] == "number" for f in features) == 3
    assert sum(f["nullable"] for f in features) == 9


def test_schema_survives_missing_model(client_for, model_dir):
    (model_dir / ARTIFACT_NAME).unlink()
    assert client_for(model_dir).get("/schema").status_code == 200


def test_missing_schema(client_for, model_dir):
    (model_dir / "input_schema.json").unlink()
    client = client_for(model_dir)

    response = client.get("/schema")
    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "schema_unavailable"
    assert response.get_json()["error"]["fields"] == []
    assert client.get("/health").get_json() == {"status": "unavailable", "model_version": None}
