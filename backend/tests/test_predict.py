import pytest

from app import create_app
from model_service import ARTIFACT_NAME, ModelService

WARNING = "Uso exclusivamente acadêmico; não utilizar para consumo real."


@pytest.fixture(scope="module")
def client():
    return create_app(ModelService()).test_client()


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.get_json()["error"]["code"] == code
    return response.get_json()["error"]["fields"]


def test_prediction(client, payload):
    response = client.post("/predict", json=payload)
    body = response.get_json()

    assert response.status_code == 200
    assert list(body) == ["prediction", "label", "model_version", "warning"]
    assert body["prediction"] in {"e", "p"}
    assert body["model_version"] == "1.0.0"
    assert body["warning"] == WARNING


def test_every_nullable_field_null(client, payload):
    features = client.get("/schema").get_json()["features"]
    payload.update({f["name"]: None for f in features if f["nullable"]})
    assert client.post("/predict", json=payload).status_code == 200


def test_key_order_does_not_matter(client, payload):
    reordered = dict(reversed(payload.items()))
    first = client.post("/predict", json=payload).get_json()
    assert client.post("/predict", json=reordered).get_json() == first


@pytest.mark.parametrize(
    "data, content_type",
    [
        ("{}", "text/plain"),
        ("", "application/json"),
        ('{"cap-diameter": ', "application/json"),
        ('{"cap-diameter": NaN}', "application/json"),
        ('{"cap-diameter": -Infinity}', "application/json"),
        (b"\xff\xfe", "application/json"),
    ],
)
def test_invalid_json(client, data, content_type):
    response = client.post("/predict", data=data, content_type=content_type)
    assert assert_error(response, 400, "invalid_json") == []


@pytest.mark.parametrize("data", ["[]", '"texto"', "1", "true", "null"])
def test_body_must_be_an_object(client, data):
    response = client.post("/predict", data=data, content_type="application/json")
    assert_error(response, 400, "invalid_body")


@pytest.mark.parametrize(
    "field, value, code",
    [
        ("cap-diameter", None, "null_not_allowed"),
        ("cap-diameter", "12.5", "invalid_type"),
        ("cap-diameter", True, "invalid_type"),
        ("cap-diameter", [1], "invalid_type"),
        ("cap-diameter", 10**400, "non_finite_number"),
        ("cap-shape", None, "null_not_allowed"),
        ("cap-shape", 1, "invalid_type"),
        ("cap-shape", "", "unknown_category"),
        ("cap-shape", "S", "unknown_category"),
        ("cap-shape", " s", "unknown_category"),
        ("stem-root", "?", "unknown_category"),
        ("class", "p", "extra_field"),
        ("class_label", "p", "extra_field"),
    ],
)
def test_invalid_field(client, payload, field, value, code):
    payload[field] = value
    fields = assert_error(client.post("/predict", json=payload), 422, "validation_error")
    assert [(f["field"], f["code"]) for f in fields] == [(field, code)]


def test_number_overflow_in_json_literal(client):
    data = '{"cap-diameter": 1e400}'
    response = client.post("/predict", data=data, content_type="application/json")
    fields = assert_error(response, 422, "validation_error")
    assert (fields[0]["field"], fields[0]["code"]) == ("cap-diameter", "non_finite_number")


def test_every_field_is_required(client, payload):
    for name in payload:
        partial = {key: value for key, value in payload.items() if key != name}
        fields = assert_error(client.post("/predict", json=partial), 422, "validation_error")
        assert [(f["field"], f["code"]) for f in fields] == [(name, "missing_field")]


def test_errors_follow_schema_order_then_extras(client, payload):
    payload.update({"zz": 1, "season": "x", "cap-diameter": "a", "aa": 1})
    fields = assert_error(client.post("/predict", json=payload), 422, "validation_error")
    assert [f["field"] for f in fields] == ["cap-diameter", "season", "aa", "zz"]


def test_validation_comes_before_availability(payload, model_dir):
    (model_dir / ARTIFACT_NAME).unlink()
    client = create_app(ModelService(model_dir)).test_client()

    assert_error(client.post("/predict", json=payload), 503, "model_unavailable")
    assert_error(client.post("/predict", json={}), 422, "validation_error")


def test_missing_schema(payload, model_dir):
    (model_dir / "input_schema.json").unlink()
    client = create_app(ModelService(model_dir)).test_client()
    assert_error(client.post("/predict", json=payload), 503, "model_unavailable")


class BrokenModel:
    def __init__(self, output):
        self.output = output

    def predict(self, frame):
        if self.output is None:
            raise RuntimeError("detalhe interno /caminho/secreto")
        return [self.output]


@pytest.mark.parametrize("output", [None, "x"])
def test_inference_failure_is_generic(payload, output):
    service = ModelService()
    service.model = BrokenModel(output)
    response = create_app(service).test_client().post("/predict", json=payload)

    assert_error(response, 500, "internal_error")
    assert "secreto" not in response.get_data(as_text=True)
