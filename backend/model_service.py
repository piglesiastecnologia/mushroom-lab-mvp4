"""Carga confiável do modelo: tudo é conferido uma vez, na inicialização."""

import hashlib
import io
import json
import logging
import warnings
from functools import lru_cache
from pathlib import Path

import joblib
import numpy
import pandas
import sklearn
from sklearn.exceptions import InconsistentVersionWarning

from validation import load_schema

MODEL_DIR = Path(__file__).resolve().parent / "model"
ARTIFACT_NAME = "mushroom_pipeline_v1.joblib"
# Fixado no código de propósito: o metadata.json pode ser editado junto com o artefato.
TRUSTED_SHA256 = "3084ce385bd963eed1ada0a0af1df4133776a077004781efbf3895c45b8dd590"
MODEL_VERSION = "1.0.0"
CLASSES = ["e", "p"]

logger = logging.getLogger(__name__)


class ModelService:
    """Estado do modelo no processo. Uma falha deixa o serviço indisponível, sem retentativa."""

    def __init__(self, model_dir=MODEL_DIR):
        self.schema = None
        self.model_version = None
        self.model = None
        try:
            self.schema = load_schema(model_dir / "input_schema.json", MODEL_VERSION)
            metadata = self._load_metadata(model_dir / "model_metadata.json")
            self.model_version = MODEL_VERSION
            self._check_dependencies(metadata)
            self.model = self._load_model(model_dir / ARTIFACT_NAME)
        except Exception:  # fronteira de inicialização: o detalhe fica só no log do servidor
            logger.exception("Modelo indisponível")

    @property
    def ready(self):
        return self.model is not None

    def predict(self, frame):
        prediction = str(self.model.predict(frame)[0])
        if prediction not in CLASSES:
            raise RuntimeError("classe de saída fora de e/p")
        return prediction

    @staticmethod
    def _load_metadata(path):
        metadata = json.loads(path.read_text(encoding="utf-8"))
        if metadata["model_version"] != MODEL_VERSION:
            raise ValueError("versão do metadata diferente da release")
        return metadata

    @staticmethod
    def _check_dependencies(metadata):
        expected = {
            "pandas": (metadata["provenance"]["pandas_version"], pandas.__version__),
            "scikit-learn": (metadata["provenance"]["sklearn_version"], sklearn.__version__),
            "numpy": (metadata["numpy_version"], numpy.__version__),
            "joblib": (metadata["joblib_version"], joblib.__version__),
        }
        divergent = [
            name for name, (trained, installed) in expected.items() if trained != installed
        ]
        if divergent:
            raise RuntimeError(f"versões diferentes do treinamento: {', '.join(divergent)}")

    def _load_model(self, path):
        # joblib executa código: o hash é conferido sobre os mesmos bytes que serão carregados.
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != TRUSTED_SHA256:
            raise RuntimeError("SHA-256 do artefato não confere")
        with warnings.catch_warnings():
            warnings.simplefilter("error", InconsistentVersionWarning)
            model = joblib.load(io.BytesIO(content))
        names = [feature["name"] for feature in self.schema["features"]]
        if list(model.feature_names_in_) != names:
            raise RuntimeError("features do modelo diferentes do schema")
        if list(model.classes_) != CLASSES:
            raise RuntimeError("classes do modelo diferentes de e/p")
        return model


@lru_cache(maxsize=1)
def get_model_service():
    """Instância única por processo."""
    return ModelService()
