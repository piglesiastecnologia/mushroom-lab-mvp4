# Mushroom Lab 🍄 — MVP4 Engenharia de Software, PUC-Rio

Autora: Pamela Iglesias · Pós-graduação em Engenharia de Software, PUC-Rio

Classificação binária de cogumelos **simulados** com scikit-learn, com uma aplicação full stack que carrega o modelo treinado e exibe a predição. O projeto usa o [Secondary Mushroom Dataset (UCI 848)](https://doi.org/10.24432/C5FP5Q).

> ⚠️ **Uso exclusivamente acadêmico.** As predições descrevem uma base simulada e não servem para decidir o consumo de cogumelos reais. A classe `p` reúne cogumelos venenosos e de comestibilidade desconhecida, então uma predição `e` não significa "seguro".

## Entregáveis

| Item | Onde |
|---|---|
| Notebook de machine learning (Colab) | [notebooks/MVP4_Mushroom.ipynb](notebooks/MVP4_Mushroom.ipynb) · [Abrir no Colab](https://colab.research.google.com/github/piglesiastecnologia/mushroom-lab-mvp4/blob/main/notebooks/MVP4_Mushroom.ipynb) |
| Aplicação full stack | [backend/](backend/) (API Flask) e [frontend/](frontend/) (HTML, CSS e JavaScript) |
| Teste de desempenho do modelo (PyTest) | [backend/tests/test_model_quality.py](backend/tests/test_model_quality.py) |
| Vídeo de apresentação (até 3 min) | [YouTube](https://youtu.be/hcGms8AGR3g) |

## Notebook

O notebook carrega a base pela URL da UCI e roda do início ao fim no Google Colab, sem configuração extra. Ele cobre:
- holdout estratificado (80/20, semente 42);
- normalização e padronização;
- KNN, Árvore de Classificação, Naive Bayes e SVM com validação cruzada de 5 folds;
- otimização de hiperparâmetros, comparação dos modelos e exportação do pipeline.

As seções finais trazem a análise dos resultados, os pontos de atenção, a reflexão sobre desenvolvimento seguro e a conclusão.

Resumo do resultado:

| | |
|---|---|
| Modelo escolhido | SVC (kernel RBF, C=10) em pipeline com imputação, One-Hot e StandardScaler |
| Base | 61.069 linhas → 60.923 após remover repetições exatas; 48.738 para desenvolvimento e 12.185 para teste |
| Holdout | F1 macro 1,0, sem nenhum `p` previsto como `e` |
| Artefato | `backend/model/mushroom_pipeline_v1.joblib`, SHA-256 `3084ce385bd963eed1ada0a0af1df4133776a077004781efbf3895c45b8dd590` |

O 1,0 vale para esta base simulada e quase separável. Os limites estão na seção 17 do notebook.

## Aplicação

O backend Flask carrega o pipeline uma única vez, confere o SHA-256 do arquivo antes do `joblib.load` e expõe:

| Rota | Função |
|---|---|
| `GET /` | formulário (frontend servido na mesma origem) |
| `POST /predict` | recebe as 20 características e devolve a classe prevista |
| `GET /schema` | campos aceitos, categorias e quais admitem "não informado" |
| `GET /health` | estado da API e versão do modelo |
| `GET /docs/` | documentação Swagger |

### Como executar

Pré-requisito: Python 3.11. A partir da raiz do repositório:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
../.venv/bin/python -m flask --app app:create_app run --host 127.0.0.1 --port 5001 --no-reload
```

Depois, abra `http://127.0.0.1:5001/`. A porta é a 5001 porque, no macOS, o AirPlay ocupa a 5000.

### Testes

Dentro de `backend/`:

```bash
../.venv/bin/python -m pytest -q
```

O teste de desempenho carrega o modelo real, sem mock, e calcula o F1 macro numa amostra rotulada de 200 linhas do holdout (`backend/model/evaluation_fixture.csv`). Se o resultado ficar abaixo de **0,70**, o teste falha e o modelo substituto não deve ser implantado.

## Desenvolvimento seguro

A base não tem dados pessoais. A reflexão sobre anonimização num cenário real e as práticas aplicadas na aplicação estão na **seção 18 do notebook**. Em resumo, a aplicação:
- confere a integridade do modelo antes de carregá-lo e nunca aceita upload de modelo;
- valida a entrada de forma estrita;
- não treina o modelo em requisição;
- fixa as versões das dependências;
- mantém um aviso permanente de uso acadêmico.

## Estrutura

```
backend/    API Flask, validação, carga do modelo e testes
  model/    pipeline v1.0.0, metadados, esquema de entrada e amostra de avaliação
frontend/   formulário e exibição da predição
notebooks/  notebook do Colab
docs/adr/   decisões registradas
```

## Referências

- Wagner, D., Heider, D., & Hattab, G. (2021). Secondary Mushroom [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5FP5Q. Licença CC BY 4.0.
- Pedregosa et al. (2011). Scikit-learn: Machine Learning in Python. JMLR 12, pp. 2825–2830.
