"""Documentação Swagger: especificação OpenAPI 3.0.3 em /openapi.json e interface em /docs.

Os campos de entrada são gerados a partir do input_schema.json, para que a
documentação não tenha uma segunda lista de categorias.
"""

import json

from flask import jsonify
from flask_swagger_ui import get_swaggerui_blueprint

DOCS_URL = "/docs"
SPEC_URL = "/openapi.json"
TITLE = "MushroomLab API"
# Fonte única dos textos de 404 e 405: os handlers do app.py e a documentação usam estes.
NOT_FOUND_ERROR = {"code": "not_found", "message": "Recurso não encontrado."}
METHOD_NOT_ALLOWED_ERROR = {
    "code": "method_not_allowed",
    "message": "Método não permitido para este recurso.",
}
NOT_FOUND_EXAMPLE = {"error": {**NOT_FOUND_ERROR, "fields": []}}
METHOD_NOT_ALLOWED_EXAMPLE = {"error": {**METHOD_NOT_ALLOWED_ERROR, "fields": []}}

# Os exemplos entram na descrição porque o Swagger UI não exibe respostas sem referência.
DESCRIPTION = (
    "Classificação experimental de cogumelos. Uso exclusivamente acadêmico; "
    "não utilizar para consumo real. A API não retorna probabilidade.\n\n"
    "**Erros 404 e 405.** Em toda a aplicação, inclusive páginas e arquivos estáticos, "
    "respondem em JSON no mesmo envelope dos demais erros, qualquer que seja o `Accept`. "
    "O 405 traz o cabeçalho `Allow` com os métodos aceitos. `HEAD` não tem corpo, e o "
    "`OPTIONS` automático e os redirecionamentos não mudam.\n\n"
    f"404: `{json.dumps(NOT_FOUND_EXAMPLE, ensure_ascii=False)}`\n\n"
    f"405: `{json.dumps(METHOD_NOT_ALLOWED_EXAMPLE, ensure_ascii=False)}`"
)

UI_CONFIG = {
    "app_name": TITLE,
    # Sem a barra superior, que permitiria carregar a especificação de outro endereço.
    "layout": "BaseLayout",
    # Por padrão o Swagger UI pode consultar o validator.swagger.io, fora da máquina.
    "validatorUrl": None,
}

EXAMPLE_PAYLOAD = {
    "cap-diameter": 12.5, "cap-shape": "s", "cap-surface": None,
    "cap-color": "u", "does-bruise-or-bleed": "f",
    "gill-attachment": "s", "gill-spacing": "c", "gill-color": "b",
    "stem-height": 8.5, "stem-width": 22.5, "stem-root": None,
    "stem-surface": None, "stem-color": "u", "veil-type": None,
    "veil-color": None, "has-ring": "f", "ring-type": "f",
    "spore-print-color": None, "habitat": "d", "season": "a",
}


def init_docs(app, schema):
    spec = build_spec(schema)

    @app.get(SPEC_URL)
    def openapi_spec():
        return jsonify(spec)

    app.register_blueprint(get_swaggerui_blueprint(DOCS_URL, SPEC_URL, config=UI_CONFIG))


def build_spec(schema):
    return {
        "openapi": "3.0.3",
        "info": {"title": TITLE, "version": "1.0.0", "description": DESCRIPTION},
        "paths": _paths(),
        "components": {
            "schemas": {
                "PredictionInput": _input_component(schema),
                "Prediction": _prediction_component(),
                "Error": _error_component(),
            },
            "responses": _routing_error_responses(),
        },
    }


def _paths():
    return {
        "/predict": {
            "post": {
                "tags": ["Predição"],
                "summary": "Classifica uma amostra.",
                "requestBody": {"required": True, "content": _json_content("PredictionInput")},
                "responses": {
                    "200": _response("Classe prevista.", "Prediction"),
                    "400": _response("invalid_json ou invalid_body.", "Error"),
                    "422": _response("validation_error, com os campos a corrigir.", "Error"),
                    "500": _response("internal_error.", "Error"),
                    "503": _response("model_unavailable.", "Error"),
                },
            }
        },
        "/schema": {
            "get": {
                "tags": ["Status"],
                "summary": "Campos, categorias, rótulos e aviso do modelo.",
                "responses": {
                    "200": {"description": "Conteúdo do input_schema.json."},
                    "503": _response("schema_unavailable.", "Error"),
                },
            }
        },
        "/health": {
            "get": {
                "tags": ["Status"],
                "summary": "Prontidão do modelo.",
                "responses": {
                    "200": {"description": "Modelo carregado."},
                    "503": {"description": "Modelo indisponível."},
                },
            }
        },
    }


def _input_component(schema):
    if schema is None:
        return {"type": "object", "description": "Schema indisponível."}

    properties = {}
    for feature in schema["features"]:
        field = {"type": feature["type"]}
        if feature["type"] == "string":
            field["enum"] = list(feature["observed_categories"])
        if feature["nullable"]:
            field["nullable"] = True
            # No OpenAPI 3.0.3, um enum só aceita null se ele estiver na lista.
            if "enum" in field:
                field["enum"].append(None)
        properties[feature["name"]] = field

    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(properties),
        "properties": properties,
        "example": EXAMPLE_PAYLOAD,
    }


def _prediction_component():
    return _object(
        prediction={"type": "string", "enum": ["e", "p"]},
        label={"type": "string", "example": "comestível (classe experimental)"},
        model_version={"type": "string", "example": "1.0.0"},
        warning={"type": "string"},
    )


def _error_component():
    field_error = _object(
        field={"type": "string"}, code={"type": "string"}, message={"type": "string"}
    )
    error = _object(
        code={"type": "string", "example": "validation_error"},
        message={"type": "string"},
        fields={"type": "array", "items": field_error},
    )
    return _object(error=error)


def _routing_error_responses():
    not_found = _response("not_found.", "Error")
    not_found["content"]["application/json"]["example"] = NOT_FOUND_EXAMPLE

    method_not_allowed = _response("method_not_allowed.", "Error")
    method_not_allowed["content"]["application/json"]["example"] = METHOD_NOT_ALLOWED_EXAMPLE
    method_not_allowed["headers"] = {
        "Allow": {"description": "Métodos aceitos pelo recurso.", "schema": {"type": "string"}}
    }

    return {"NotFound": not_found, "MethodNotAllowed": method_not_allowed}


def _object(**properties):
    return {"type": "object", "required": list(properties), "properties": properties}


def _json_content(component):
    return {"application/json": {"schema": {"$ref": f"#/components/schemas/{component}"}}}


def _response(description, component):
    return {"description": description, "content": _json_content(component)}
