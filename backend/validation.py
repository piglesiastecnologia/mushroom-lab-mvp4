"""Regras puras derivadas do input_schema.json."""

import json
import math

import numpy as np
import pandas as pd

FEATURE_COUNT = 20
FEATURE_TYPES = {"number", "string"}


def load_schema(path, model_version):
    """Lê o schema embarcado e recusa um arquivo incompatível com a release."""
    schema = json.loads(path.read_text(encoding="utf-8"))
    if schema["model_version"] != model_version:
        raise ValueError("versão do schema diferente da release")

    features = schema["features"]
    names = {feature["name"] for feature in features}
    if len(features) != FEATURE_COUNT or len(names) != FEATURE_COUNT:
        raise ValueError("o schema deve ter 20 features distintas")
    for feature in features:
        if feature["type"] not in FEATURE_TYPES or not isinstance(feature["nullable"], bool):
            raise ValueError("tipo ou nullable inválido no schema")
        if feature["type"] == "string" and not feature["observed_categories"]:
            raise ValueError("categoria sem valores no schema")

    if set(schema["labels"]) != {"e", "p"} or not schema["warning"]:
        raise ValueError("rótulos ou aviso ausentes no schema")

    return {key: schema[key] for key in ("model_version", "features", "labels", "warning")}


def validate_payload(payload, features):
    """Devolve os erros na ordem do schema, seguidos dos campos extras em ordem alfabética."""
    errors = []
    for feature in features:
        name = feature["name"]
        code = _check_value(payload[name], feature) if name in payload else "missing_field"
        if code:
            errors.append((name, code))

    known = {feature["name"] for feature in features}
    errors.extend((name, "extra_field") for name in sorted(set(payload) - known))
    return errors


def _check_value(value, feature):
    if value is None:
        return None if feature["nullable"] else "null_not_allowed"

    if feature["type"] == "number":
        # bool é subclasse de int em Python: sem esta checagem, true viraria 1.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return "invalid_type"
        try:
            finite = math.isfinite(value)
        except OverflowError:  # inteiro grande demais para float
            finite = False
        return None if finite else "non_finite_number"

    if not isinstance(value, str):
        return "invalid_type"
    return None if value in feature["observed_categories"] else "unknown_category"


def to_frame(payload, features):
    """Monta a linha na ordem do treinamento. Exige um payload já validado."""
    names = [feature["name"] for feature in features]
    row = [np.nan if payload[name] is None else payload[name] for name in names]
    numeric = {feature["name"]: float for feature in features if feature["type"] == "number"}
    return pd.DataFrame([row], columns=names, dtype=object).astype(numeric)
