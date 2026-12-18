# ADR-0001 — Escolha do dataset do MVP4

Data: 04/12/2026  
Autora: Pamela Iglesias  
Status: aceito; protocolo implementado, com os ajustes registrados na [atualização de 17/12/2026](#atualização-de-17122026).

## Decisão

Usar **Secondary Mushroom, UCI 848**, especificamente `MushroomDataset/secondary_data.csv`, para classificação binária supervisionada com Python e Scikit-Learn. O alvo será `class`, com rótulos `e` e `p`. As demais 20 colunas constituem as entradas candidatas. `class` nunca entra no formulário nem em X.

A escolha já consta como aprovada no histórico de trabalho do projeto. A comprovação dessa validação deve ser preservada junto às referências acadêmicas; este ADR não constitui uma nova aprovação docente. O dataset é diferente do Mushroom antigo, UCI 73. A regra da PUC exige base diferente das utilizadas na disciplina, não apenas um identificador diferente: preservar a conferência com os exemplos das aulas.

## Contexto e critérios

O MVP exige carga por URL, classificação por métodos clássicos, holdout, transformações, comparação de KNN, Árvore de Classificação, Naive Bayes e SVM, otimização, avaliação e exportação. A aplicação deve carregar o modelo no backend, receber dados pelo frontend e exibir a classe. O notebook precisa executar independentemente da aplicação no Colab.

A base atende ao recorte: é tabular, possui alvo conhecido, combina variáveis numéricas e categóricas, cabe em um experimento acadêmico em CPU e permite explorar ausências, codificação e escalas. O volume exige controlar o custo de KNN e SVM. A seleção do dataset não garante bom desempenho nem execução rápida de toda busca de parâmetros.

## Origem, versão e licença

Fonte primária: [UCI Secondary Mushroom](https://archive.ics.uci.edu/dataset/848/secondary+mushroom+dataset).  
Referência: Wagner, D., Heider, D., & Hattab, G. (2021). Secondary Mushroom [Dataset]. UCI Machine Learning Repository. [DOI 10.24432/C5FP5Q](https://doi.org/10.24432/C5FP5Q).  
Licença informada pela UCI: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Manter atribuição, indicar adaptações e separar a licença dos dados da licença escolhida para o código.

URL já utilizada no notebook: `https://archive.ics.uci.edu/static/public/848/secondary+mushroom+dataset.zip`. O download contém `MushroomDataset.zip`; dentro dele está o CSV, separado por ponto e vírgula, e o dicionário `secondary_data_meta.txt`.

Identidade do CSV registrada na auditoria de 02/12/2026:  
`c0eb333df5747171cfc4356c966434b4e9ba1f099c4a0aa2c27f545853e6d203`

Os números abaixo foram recuperados do guia e do notebook Aula 01 existentes. Não representam uma nova execução do CSV em 04/12. Devem ser reconferidos quando o notebook for executado.

| Característica | Auditoria registrada |
|---|---:|
| Observações brutas | 61.069 |
| Colunas totais | 21 |
| Entradas numéricas | 3 |
| Entradas categóricas | 17 |
| Classe p | 33.888 |
| Classe e | 27.181 |
| Colunas com ausências | 9 |
| Duplicatas completas além da primeira | 146 |
| Grupos de X idênticos com classes diferentes | 0 |

A página UCI contém inconsistências: o resumo apresenta 61.068 observações e declara ausência de valores faltantes, mas a descrição cita 61.069 e a tabela de variáveis reconhece ausências. O arquivo efetivamente carregado, identificado por hash, será a referência operacional. Divergência de hash demanda investigação, não alteração silenciosa da expectativa.

## Semântica e limites

São cogumelos simulados a partir de informações de espécies. A classe `p` inclui venenosos e exemplos de comestibilidade desconhecida ou não recomendada. A saída deve dizer “classe p no dataset”, com esse significado explicado, sem afirmar diagnóstico biológico.

Não há identificador explícito de espécie no CSV usado. Um holdout aleatório mede desempenho nessa distribuição simulada e não comprova generalização para espécies novas. Remover duplicatas exatas reduz uma fonte de vazamento, mas não elimina todas as correlações entre exemplos derivados de espécies.

Trata-se de demonstração acadêmica. A interface não deve orientar consumo de cogumelos reais. Não há dados pessoais aparentes nesse esquema; a reflexão de segurança deve explicar por que anonimização não é necessária aqui e abordar validação de entrada, dependências, origem dos artefatos e ausência de segredos no repositório.

## Protocolo proposto

1. Preservar os dados brutos e validar esquema, classes e hash. Registrar contagens antes e depois de cada limpeza.
2. Remover duplicatas completas antes da divisão, documentando a decisão. Se a contagem persistir, o total esperado após essa operação será 60.923. Interromper e investigar se aparecerem entradas idênticas com rótulos conflitantes.
3. Separar X/y e fazer holdout estratificado: proposta de 80% desenvolvimento e 20% teste, embaralhamento e `random_state=42`. Registrar a proporção e os índices. Usar validação cruzada estratificada de 3 folds somente no desenvolvimento para comparar e otimizar.
4. Ajustar imputação, codificação e escalas dentro de pipelines em cada fold. Não ajustar transformações na base inteira. Avaliar `StandardScaler` e `MinMaxScaler` nas variáveis numéricas para contemplar padronização e normalização de escala, justificando seu uso por algoritmo.
5. Começar com ausências categóricas representadas por categoria explícita e One-Hot Encoding. Categoria de ausência não significa biologicamente “não possui”. Códigos `f` e `?` devem manter o sentido por coluna; não substituir todos por NaN indiscriminadamente. Alternativas, como excluir colunas muito incompletas, serão comparadas apenas no desenvolvimento.
6. Manter as 20 entradas como esquema candidato inicial. Uma eventual seleção de variáveis deve ser registrada e refletida no contrato da API. Não remover uma coluna só por ultrapassar um percentual arbitrário de ausências.
7. Comparar DummyClassifier, KNN, DecisionTreeClassifier, uma variante justificada de Naive Bayes e SVM. Proposta inicial: GaussianNB com representação densa, medindo o custo da conversão. Outras variantes exigem rever a representação e suas hipóteses.
8. Começar com buscas pequenas. Usar o mesmo protocolo de validação para os candidatos. Se for necessária subamostragem para custo, aplicá-la somente no desenvolvimento e documentar tamanho, semente e comparabilidade. Não reduzir o teste por conveniência após observar resultados.
9. Selecionar por F1 macro médio na validação cruzada; analisar também recall de p, acurácia e matriz de confusão. Definir o vencedor antes de abrir o teste final. Registrar tempo de treino e inferência como critério secundário.
10. Exportar o pipeline completo, esquema, versões e metadados. O backend faz inferência e não treina a cada requisição. Comparar predições antes e depois da serialização em exemplos fixos.

## PyTest e requisito de desempenho

PyTest permanece obrigatório, conforme esclarecimento de Pamela em 04/12/2026; a assertion pode usar um limite flexível. Proposta inicial: `F1 macro >= 0.70`, configurado explicitamente e justificado antes de consultar o holdout. Esse número é uma decisão acadêmica proposta, não um patamar exigido pela PUC e não um resultado alcançado.

O teste deve carregar o pipeline realmente distribuído, ler a partição reservada de avaliação, executar predict, calcular F1 macro com as duas classes explícitas e verificar o limite. Verificar também que há amostras das duas classes e que o conjunto não está vazio. Um teste apenas de tipo, faixa do resultado ou existência do arquivo não comprova desempenho. Se o limite não for atingido, investigar o experimento sem rebaixá-lo somente para obter aprovação.

O holdout pode servir ao teste de regressão do artefato fixado. Depois de usado repetidamente para orientar melhorias, deixa de fornecer uma estimativa independente para modelos futuros. Mudanças posteriores devem usar nova avaliação independente quando o objetivo for estimar generalização.

## Alternativas consideradas

| Alternativa | Avaliação |
|---|---|
| Mushroom antigo, UCI 73 | Outra base; maior risco de coincidir com exemplos de aula. Não confundir com UCI 848. |
| Imagens de cogumelos | Exigem outro fluxo de representação e ampliam o escopo para o prazo. |
| Dados corporativos privados | Acrescentam autorização, confidencialidade e dificuldade de reprodução pública. |

Essas alternativas são comparação de escopo, sem benchmark executado entre datasets.

## Consequências e revisão

Benefícios: problema claro, reprodução pública, diversidade de transformações e integração com formulário. Custos: códigos pouco intuitivos, muitas ausências e custo computacional de alguns algoritmos. Rever o ADR se a origem mudar, a restrição de dataset da disciplina não for atendida ou o custo inviabilizar a execução no Colab. Registrar mudanças metodológicas em nova versão ou ADR específico.

## Evidências de referência

- PUC-Rio, “Requisitos para o Desenvolvimento do MVP-SPRINT4.pdf”, pp. 1–4: contexto, notebook, aplicação, PyTest, segurança e entrega.
- `MVP4_Aula_01.ipynb`, versão existente de 02/12/2026: seções 3–10 e registro da auditoria.
- `MVP4_Guia_Aula_01.md`, versão existente de 02/12/2026: auditoria e pendências.
- Página UCI consultada em 04/12/2026 para origem, licença, semântica e inconsistências de metadados.

## Atualização de 17/12/2026

As seções acima preservam a decisão como foi escrita em 04/12/2026. Esta atualização registra o que foi confirmado e o que mudou na implementação, com base no [notebook final](../../notebooks/MVP4_Mushroom.ipynb) executado no Google Colab. O arquivo também foi renomeado de `ADR-001-Dataset.md` para o padrão de quatro dígitos.

**Números reconferidos.** O SHA-256 do CSV é o mesmo da auditoria de 02/12/2026, e as contagens da tabela se confirmaram: 61.069 observações, 33.888 da classe `p`, 27.181 da classe `e`, 9 colunas com ausências, 146 duplicatas e nenhuma entrada idêntica com rótulos conflitantes. Após a limpeza restaram 60.923 linhas: 48.738 para desenvolvimento e 12.185 para teste.

**O que mudou em relação ao protocolo proposto:**

| Item | Proposta de 04/12 | Implementado |
|---|---|---|
| 3. Validação cruzada | 3 folds estratificados | 5 folds estratificados |
| 9. Seleção do modelo | maior F1 macro médio, com recall de `p` como apoio | F1 macro mínimo de 0,70; depois maior recall de `p`; F1 macro a até 0,0005 do melhor; desempate por latência mediana e tamanho do artefato |

**Resultado.** O modelo escolhido foi o SVC com kernel RBF e C=10. O F1 macro no holdout foi 1,0, valor que descreve esta base simulada e não comprova generalização para espécies novas. O limite de F1 macro ≥ 0,70 foi mantido e é verificado em `backend/tests/test_model_quality.py`.

O contrato da API que usa as 20 entradas está no [ADR-0002](ADR-0002-contrato-api-predicao.md). O notebook da Aula 01, citado nas evidências, foi substituído pelo notebook final e não faz mais parte do repositório.
