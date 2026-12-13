import shutil

import pytest

from api_docs import EXAMPLE_PAYLOAD
from app import create_app
from model_service import MODEL_DIR, ModelService


@pytest.fixture
def payload():
    """Amostra simulada, a mesma do exemplo do Swagger."""
    return dict(EXAMPLE_PAYLOAD)


@pytest.fixture
def model_dir(tmp_path):
    """Cópia descartável da release, para simular arquivos ausentes ou adulterados."""
    return shutil.copytree(MODEL_DIR, tmp_path / "model")


@pytest.fixture
def client_for():
    def build(model_dir=MODEL_DIR):
        return create_app(ModelService(model_dir)).test_client()

    return build
