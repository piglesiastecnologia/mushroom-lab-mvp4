import json
import re

from app import create_app
from model_service import ARTIFACT_NAME, ModelService


def spec_of(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    return response.get_json()


def test_spec_matches_the_api_routes(client_for):
    client = client_for()
    spec = spec_of(client)

    # A especificação é escrita à parte das rotas; este teste impede que divirjam.
    routes = {
        (rule.rule, method.lower())
        for rule in client.application.url_map.iter_rules()
        if rule.endpoint in client.application.view_functions
        and not rule.rule.startswith(("/docs", "/static", "/openapi.json"))
        and rule.rule != "/"  # a página não faz parte do contrato da API
        for method in rule.methods - {"HEAD", "OPTIONS"}
    }
    documented = {
        (path, method) for path, operations in spec["paths"].items() for method in operations
    }

    assert spec["openapi"] == "3.0.3"
    assert documented == routes


def test_every_reference_points_to_an_existing_component(client_for):
    spec = spec_of(client_for())

    references = re.findall(r'"\$ref": "#/components/schemas/(\w+)"', json.dumps(spec))

    assert references
    assert set(references) <= set(spec["components"]["schemas"])


def test_spec_documents_the_routing_errors(client_for):
    client = client_for()
    spec = spec_of(client)
    responses = spec["components"]["responses"]

    assert "`Allow`" in spec["info"]["description"]
    assert "Allow" in responses["MethodNotAllowed"]["headers"]
    # A documentação é comparada com a resposta real, inclusive a message.
    for name, path in (("NotFound", "/nao-existe"), ("MethodNotAllowed", "/predict")):
        content = responses[name]["content"]["application/json"]
        body = client.get(path).get_json()
        assert content["schema"] == {"$ref": "#/components/schemas/Error"}
        assert content["example"] == body
        assert json.dumps(body, ensure_ascii=False) in spec["info"]["description"]


def test_input_component_follows_the_model_schema(client_for):
    client = client_for()
    features = client.get("/schema").get_json()["features"]
    component = spec_of(client)["components"]["schemas"]["PredictionInput"]

    assert component["required"] == [feature["name"] for feature in features]
    for feature in features:
        field = component["properties"][feature["name"]]
        assert field["type"] == feature["type"]
        assert field.get("nullable", False) == feature["nullable"]
        if feature["type"] == "string":
            expected = list(feature["observed_categories"])
            if feature["nullable"]:
                expected.append(None)
            assert field["enum"] == expected


def test_swagger_example_is_accepted_by_predict(client_for):
    client = client_for()
    example = spec_of(client)["components"]["schemas"]["PredictionInput"]["example"]

    assert client.post("/predict", json=example).status_code == 200


def test_docs_page_only_uses_local_assets(client_for):
    client = client_for()
    response = client.get("/docs", follow_redirects=True)
    page = response.get_data(as_text=True)

    assets = re.findall(r'src="([^"]+)"', page)
    assets += re.findall(r'<link[^>]+href="([^"]+)"', page)

    assert response.status_code == 200
    assert assets
    for asset in assets:
        assert asset.startswith("/docs/"), asset
        assert client.get(asset).status_code == 200, asset
    assert '"url": "/openapi.json"' in page
    assert '"validatorUrl": null' in page


def test_docs_stay_available_without_the_model(model_dir):
    (model_dir / ARTIFACT_NAME).unlink()
    client = create_app(ModelService(model_dir)).test_client()

    assert client.get("/docs/").status_code == 200
    assert "/predict" in spec_of(client)["paths"]


def test_docs_stay_available_without_the_input_schema(model_dir):
    (model_dir / "input_schema.json").unlink()
    client = create_app(ModelService(model_dir)).test_client()

    assert client.get("/docs/").status_code == 200
    component = spec_of(client)["components"]["schemas"]["PredictionInput"]
    assert component["description"] == "Schema indisponível."
