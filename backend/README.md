# Backend

A API Flask carrega o pipeline treinado e recebe as características para predição. Os testes, incluindo o de desempenho do modelo com PyTest, ficam em `tests/`.

## Como executar

Pré-requisito: Python 3.11. A partir da raiz do repositório:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
../.venv/bin/python -m flask --app app:create_app run --host 127.0.0.1 --port 5001 --no-reload
```

A mesma origem serve tudo:

- `http://127.0.0.1:5001/`: formulário (`frontend/`)
- `http://127.0.0.1:5001/docs/`: Swagger UI

A porta é a 5001 porque, no macOS, o AirPlay também escuta a 5000 e o navegador pode receber 403 sem chegar à API.

## Testes

Dentro de `backend/`:

```bash
../.venv/bin/python -m pytest -q
```
