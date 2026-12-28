# Notebooks do IndustrialVision AI

## Notebook principal

[Experimentos e avaliação — KolektorSDD2](../KolektorSDD2_DIO_Comparativo.ipynb)

Reúne preparação dos dados, CNN, Transfer Learning com VGG16,
treinamento do zero, Grad-CAM e avaliação comparativa.

Também inclui controles para validação cruzada, balanceamento,
Data Augmentation e otimização com Optuna.

## Resultados

Consulte a [avaliação final](../docs/final-evaluation.md)
e o [guia técnico](../docs/portfolio.md).

## Auditoria de experimentos

[Notebook de auditoria](IndustrialVision_Auditoria_Colab.ipynb) ·
[Abrir no Google Colab](https://colab.research.google.com/github/Tasinato/kolektor-sdd2-transfer-learning/blob/main/notebooks/IndustrialVision_Auditoria_Colab.ipynb)

O notebook consulta os registros privados do MLflow, Optuna e SQLite,
verifica a integridade dos backups e gera um relatório de cobertura
dos experimentos.

A auditoria não inicia treinamentos nem modifica os pesos finais.
Bancos, checkpoints e credenciais permanecem privados.
