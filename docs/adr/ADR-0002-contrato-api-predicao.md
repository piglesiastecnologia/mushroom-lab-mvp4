# ADR-0002 — Contrato da API de predição e documentação local

Data: 13/12/2026  
Aprovado por: Pamela Iglesias, em 13/12/2026  
Status: aceito e implementado.

> Versão do repositório, revisada em 17/12/2026. Mantém as decisões aceitas em 13/12/2026, sem as referências internas de trabalho, e registra o estado da implementação.

## Contexto

A aplicação integra um formulário de 20 atributos ao pipeline treinado v1.0.0, sem retreino, persistência ou probabilidade. `backend/` e `frontend/` ficam separados na raiz do repositório. O resultado é acadêmico e não fundamenta decisões de consumo real.

## Alternativas consideradas

| Alternativa | Avaliação |
|---|---|
| Flask + HTML/CSS/JS, mesma origem | Escolhida: suficiente para o formulário e sem build de frontend. |
| Flask + React | Não escolhida: traria build e dependências sem necessidade identificada. |
| Objeto único com validação estrita | Escolhido: evita ambiguidade e transformações silenciosas. |
| Wrapper, predição em lote ou conversão automática de tipos | Não escolhidos: ampliam o contrato sem uso no formulário. |
| Swagger com arquivos locais | Escolhido: funciona sem rede externa. |
| Swagger via CDN | Não escolhido: depende de rede durante a execução. |

## Decisão

### Transporte

API JSON em UTF-8, na mesma origem do frontend, sem CORS aberto, autenticação, banco ou upload. `GET /` serve a página e `/static/` serve os arquivos de `frontend/`.

### Entrada e validação

`POST /predict` recebe um único objeto com as 20 chaves obrigatórias. A ordem das chaves no JSON é livre; o backend monta a linha na ordem do treinamento. Tipos, categorias e campos que aceitam `null` vêm de `backend/model/input_schema.json`, que é a fonte única.

- Campos extras são rejeitados, inclusive `class` e `class_label`.
- Números precisam ser números JSON finitos. Booleanos, textos numéricos e `null` são rejeitados.
- Categorias exigem correspondência exata com `observed_categories`, sem ajuste de espaços ou maiúsculas.
- `null` só é aceito em 9 campos e vira `np.nan`: `cap-surface`, `gill-attachment`, `gill-spacing`, `stem-root`, `stem-surface`, `veil-type`, `veil-color`, `ring-type` e `spore-print-color`.

### Resposta e erros

O sucesso (200) retorna exatamente `prediction` (`e` ou `p`), `label`, `model_version` e `warning`. Os rótulos são `comestível (classe experimental)` e `venenoso (classe experimental)`. O aviso é "Uso exclusivamente acadêmico; não utilizar para consumo real."

A API não retorna probabilidade. A interface explica que `p` inclui comestibilidade desconhecida ou não recomendada e não usa verde, percentuais ou indicação de consumo.

Todo erro usa o mesmo envelope, e `fields` é sempre uma lista:

```json
{"error": {"code": "…", "message": "…", "fields": []}}
```

| HTTP | Código | Condição |
|---|---|---|
| 400 | `invalid_json` | Content-Type não JSON, corpo vazio, JSON malformado ou literais NaN/Infinity |
| 400 | `invalid_body` | JSON válido que não é um objeto |
| 404 | `not_found` | Recurso inexistente |
| 405 | `method_not_allowed` | Método não aceito; a resposta mantém o cabeçalho `Allow` |
| 422 | `validation_error` | Campos ausentes ou extras, tipos, `null`, categorias ou números inválidos |
| 500 | `internal_error` | Falha inesperada na inferência ou classe de saída inválida |
| 503 | `model_unavailable` | Entrada válida, mas modelo indisponível, ou schema ausente |
| 503 | `schema_unavailable` | `GET /schema` sem schema válido |

A precedência em `/predict` é: sintaxe e corpo, validação, disponibilidade do modelo e inferência. Sem schema não há como validar a entrada, então a resposta é `model_unavailable`.

Os códigos por campo são `missing_field`, `extra_field`, `invalid_type`, `null_not_allowed`, `unknown_category` e `non_finite_number`. Eles seguem a ordem do schema, com os campos extras no fim, em ordem alfabética. As mensagens não expõem valores de categoria ou número recebidos, caminhos nem exceções.

### Estado, schema e documentação

- `GET /health`: 200 com `ready` ou 503 com `unavailable`, sem detalhes internos.
- `GET /schema`: campos, categorias, rótulos e aviso. Funciona mesmo sem o modelo carregado.
- `GET /docs/`: Swagger UI com arquivos locais, disponível mesmo sem o modelo.
- `GET /openapi.json`: especificação OpenAPI 3.0.3, gerada a partir do mesmo schema.

### Confiança no modelo

Joblib pode executar código ao carregar um arquivo. Por isso, o backend só carrega o artefato local do repositório e confere antes o SHA-256, fixado no código:

```text
3084ce385bd963eed1ada0a0af1df4133776a077004781efbf3895c45b8dd590
```

O hash comprova a identidade do arquivo; não torna segura uma origem desconhecida. A carga também confere a versão do modelo, as versões das dependências, a ordem das features e as classes. Ela ocorre uma vez por processo, sem `fit` e sem nova tentativa a cada requisição. Se algo falhar, a API informa que o modelo está indisponível.

## Consequências e limites

- A validação estrita exige manter schema, OpenAPI e implementação alinhados, o que os testes verificam.
- A mesma origem simplifica a integração e mantém os diretórios separados.
- Trocar o modelo exige atualizar o hash e a versão no código, além dos metadados.
- O contrato não comprova generalização para espécies inéditas, ausência de vazamento ou segurança alimentar.

## Implementação e evidências

| Parte do contrato | Código | Testes |
|---|---|---|
| Rotas, erros e precedência | `backend/app.py` | `test_api.py`, `test_predict.py` |
| Validação da entrada | `backend/validation.py` | `test_predict.py` |
| Hash, versões e carga única | `backend/model_service.py` | `test_model_loading.py` |
| Swagger local e OpenAPI | `backend/api_docs.py` | `test_docs.py` |
| F1 macro ≥ 0,70 com o modelo real | `backend/model/evaluation_fixture.csv` | `test_model_quality.py` |

Os códigos `not_found` e `method_not_allowed` foram acrescentados durante a implementação, para que esses erros também usem o envelope comum.

Relacionado: [ADR-0001 — Escolha do dataset do MVP4](ADR-0001-escolha-do-dataset.md).
