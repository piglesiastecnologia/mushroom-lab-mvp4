# MushroomLab — MVP4 Engenharia de Software, PUC-Rio

Aplicação full stack para classificação de cogumelos simulados com Scikit-Learn. O projeto usa o [Secondary Mushroom Dataset (UCI 848)](https://doi.org/10.24432/C5FP5Q) para estudar classificação supervisionada. As previsões se destinam à demonstração acadêmica e não orientam o consumo de cogumelos reais.

## Estrutura

- [notebooks/](notebooks/) reúne o notebook inicial de exploração e preparação.
- [backend/](backend/) receberá a API de predição, o pipeline exportado e o teste de desempenho com PyTest.
- [frontend/](frontend/) receberá o formulário e a exibição da classe prevista.
- [docs/adr/](docs/adr/) registra a decisão sobre o dataset.

## Primeira sessão

Abra [MVP4_Aula_01.ipynb](notebooks/MVP4_Aula_01.ipynb) no Google Colab e execute as células em ordem. O notebook baixa a base da UCI e explora o esquema, as classes, as ausências e as duplicatas. O treinamento dos modelos e a integração da aplicação serão implementados nas próximas etapas.

Em seguida, execute a [Aula 02](notebooks/MVP4_Aula_02.ipynb) para deduplicar a base e reservar o teste final.
