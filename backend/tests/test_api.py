import json

import pytest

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


NOT_FOUND = {"error": {"code": "not_found", "message": "Recurso não encontrado.", "fields": []}}
METHOD_NOT_ALLOWED = {
    "error": {
        "code": "method_not_allowed",
        "message": "Método não permitido para este recurso.",
        "fields": [],
    }
}
READ_METHODS = {"GET", "HEAD", "OPTIONS"}


def allowed(response):
    return set(response.headers["Allow"].split(", "))


@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/nao-existe"),
        ("POST", "/nao-existe"),
        ("GET", "/static/nao-existe.js"),
        ("GET", "/docs/nao-existe.js"),
    ],
)
def test_not_found_is_json(client_for, method, path):
    response = client_for().open(
        path, method=method, headers={"Accept": "text/html"}, data="{quebrado",
        content_type="application/json",
    )

    assert response.status_code == 404
    assert response.content_type == "application/json"
    assert response.get_json() == NOT_FOUND


@pytest.mark.parametrize(
    "method, path, methods",
    [
        ("GET", "/predict", {"POST", "OPTIONS"}),
        ("PUT", "/predict", {"POST", "OPTIONS"}),
        ("POST", "/health", READ_METHODS),
        ("POST", "/schema", READ_METHODS),
        ("POST", "/openapi.json", READ_METHODS),
        ("POST", "/", READ_METHODS),
        ("POST", "/docs/", READ_METHODS),
        ("POST", "/static/styles.css", READ_METHODS),
        ("POST", "/docs/swagger-ui.css", READ_METHODS),
    ],
)
def test_method_not_allowed_is_json_and_keeps_allow(client_for, method, path, methods):
    response = client_for().open(
        path, method=method, headers={"Accept": "text/html"}, data="{quebrado",
        content_type="application/json",
    )

    assert response.status_code == 405
    assert response.content_type == "application/json"
    assert response.get_json() == METHOD_NOT_ALLOWED
    assert allowed(response) == methods


def test_routing_errors_do_not_depend_on_the_model(client_for, model_dir, payload):
    (model_dir / ARTIFACT_NAME).unlink()
    client = client_for(model_dir)

    assert client.get("/nao-existe").get_json() == NOT_FOUND
    assert client.get("/predict").get_json() == METHOD_NOT_ALLOWED
    assert client.post("/predict", json=payload).status_code == 503


@pytest.mark.parametrize("path, status", [("/health", 200), ("/nao-existe", 404)])
def test_head_mirrors_get_without_body(client_for, path, status):
    client = client_for()
    get, head = client.get(path), client.head(path)

    assert get.status_code == head.status_code == status
    assert head.headers["Content-Type"] == get.headers["Content-Type"]
    assert head.headers["Content-Length"] == get.headers["Content-Length"]
    assert head.get_data() == b""


def test_head_on_predict_is_not_allowed(client_for):
    response = client_for().head("/predict")

    assert response.status_code == 405
    assert allowed(response) == {"POST", "OPTIONS"}
    assert response.get_data() == b""


def test_automatic_options_is_preserved(client_for):
    response = client_for().options("/predict")

    assert response.status_code == 200
    assert allowed(response) == {"POST", "OPTIONS"}


def test_docs_redirect_is_preserved(client_for):
    response = client_for().get("/docs")

    assert 300 <= response.status_code < 400
    assert response.headers["Location"].endswith("/docs/")
