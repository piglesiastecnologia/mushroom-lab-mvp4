"""Portão de qualidade: reprova o modelo embarcado que não atingir o mínimo definido.

Métrica: F1 macro, que dá o mesmo peso às duas classes. Mínimo: 0,70, fixado antes
da avaliação no holdout. A fixture é uma amostra para teste de regressão do artefato,
não uma estimativa independente de generalização.
"""

import pandas as pd
import pytest
from sklearn.metrics import f1_score, recall_score

from app import create_app
from model_service import MODEL_DIR, ModelService

MINIMUM_F1_MACRO = 0.70


@pytest.fixture(scope="module")
def service():
    service = ModelService()
    assert service.ready, "o modelo da release não carregou"
    return service


@pytest.fixture(scope="module")
def fixture_data():
    return pd.read_csv(MODEL_DIR / "evaluation_fixture.csv")


def features_of(service, data):
    return data[[feature["name"] for feature in service.schema["features"]]]


def test_fixture_is_the_expected_one(fixture_data):
    assert fixture_data.shape == (200, 21)
    assert fixture_data["class_label"].value_counts().to_dict() == {"p": 111, "e": 89}


def test_model_meets_minimum_f1_macro(service, fixture_data):
    expected = fixture_data["class_label"]
    predicted = service.model.predict(features_of(service, fixture_data))

    score = f1_score(expected, predicted, labels=["e", "p"], average="macro", zero_division=0)
    recall_p = recall_score(expected, predicted, pos_label="p", zero_division=0)
    critical = int(((expected == "p") & (predicted == "e")).sum())

    assert score >= MINIMUM_F1_MACRO, (
        f"modelo {service.model_version} reprovado: f1_macro={score:.4f} "
        f"(mínimo {MINIMUM_F1_MACRO}), recall de p={recall_p:.4f}, "
        f"venenosos classificados como comestíveis={critical}, amostras={len(expected)}"
    )


def test_api_matches_pipeline_on_every_fixture_row(service, fixture_data):
    """Garante que validação e montagem do DataFrame não alteram a entrada do modelo."""
    features = features_of(service, fixture_data)
    direct = list(service.model.predict(features))
    client = create_app(service).test_client()

    rows = features.astype(object).where(features.notna(), None).to_dict(orient="records")
    responses = [client.post("/predict", json=row) for row in rows]

    assert [response.status_code for response in responses] == [200] * len(rows)
    assert [response.get_json()["prediction"] for response in responses] == direct
