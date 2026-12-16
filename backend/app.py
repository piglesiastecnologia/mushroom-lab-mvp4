"""API Flask de predição (uso exclusivamente acadêmico)."""

import json
from pathlib import Path

from flask import Flask, jsonify, request
from werkzeug.exceptions import InternalServerError, MethodNotAllowed, NotFound

from api_docs import init_docs
from model_service import get_model_service
from validation import to_frame, validate_payload

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

FIELD_MESSAGES = {
    "missing_field": "Campo obrigatório.",
    "extra_field": "Campo não aceito.",
    "invalid_type": "Tipo inválido.",
    "null_not_allowed": "Este campo não aceita valor vazio.",
    "unknown_category": "Categoria não aceita.",
    "non_finite_number": "Número fora do intervalo aceito.",
}


def error_response(status, code, message, fields=()):
    return jsonify({"error": {"code": code, "message": message, "fields": list(fields)}}), status


def routing_error_response(error, code, message):
    # Parte da resposta do Werkzeug para não perder cabeçalhos, como o Allow do 405.
    body, _status = error_response(error.code, code, message)
    response = error.get_response()
    response.set_data(body.get_data())
    response.content_type = body.content_type
    return response


def reject_constant(value):
    """O módulo json aceita NaN e Infinity, que não fazem parte do padrão JSON."""
    raise ValueError(value)


def create_app(model_service=None, frontend_dir=FRONTEND_DIR):
    # Front e API na mesma origem: dispensa CORS.
    app = Flask(__name__, static_folder=frontend_dir, static_url_path="/static")
    app.json.sort_keys = False
    app.json.ensure_ascii = False
    service = model_service or get_model_service()
    init_docs(app, service.schema)

    def model_unavailable():
        return error_response(503, "model_unavailable", "Modelo indisponível.")

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/health")
    def health():
        status = "ready" if service.ready else "unavailable"
        body = {"status": status, "model_version": service.model_version}
        return jsonify(body), 200 if service.ready else 503

    @app.get("/schema")
    def schema():
        if service.schema is None:
            return error_response(503, "schema_unavailable", "Schema indisponível.")
        return jsonify(service.schema)

    @app.post("/predict")
    def predict():
        # Leitura manual: request.get_json() responderia 415 e aceitaria NaN.
        invalid_json = (400, "invalid_json", "Envie um corpo JSON válido.")
        if not request.is_json:
            return error_response(*invalid_json)
        try:
            payload = json.loads(request.get_data().decode("utf-8"), parse_constant=reject_constant)
        except (ValueError, RecursionError):
            return error_response(*invalid_json)
        if not isinstance(payload, dict):
            return error_response(400, "invalid_body", "O corpo deve ser um objeto JSON.")

        # Sem schema não há como validar a entrada.
        if service.schema is None:
            return model_unavailable()

        features = service.schema["features"]
        errors = validate_payload(payload, features)
        if errors:
            fields = [
                {"field": name, "code": code, "message": FIELD_MESSAGES[code]}
                for name, code in errors
            ]
            return error_response(422, "validation_error", "Revise os campos informados.", fields)
        if not service.ready:
            return model_unavailable()

        prediction = service.predict(to_frame(payload, features))
        return jsonify(
            {
                "prediction": prediction,
                "label": service.schema["labels"][prediction],
                "model_version": service.model_version,
                "warning": service.schema["warning"],
            }
        )

    # Valem para a aplicação inteira, inclusive front, assets e Swagger.
    @app.errorhandler(NotFound)
    def not_found(error):
        return routing_error_response(error, "not_found", "Recurso não encontrado.")

    @app.errorhandler(MethodNotAllowed)
    def method_not_allowed(error):
        return routing_error_response(
            error, "method_not_allowed", "Método não permitido para este recurso."
        )

    @app.errorhandler(InternalServerError)
    def internal_error(_error):
        # O Flask registra a exceção no log; o cliente recebe só a mensagem genérica.
        return error_response(500, "internal_error", "Erro interno.")

    return app
