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

O notebook auxiliar de auditoria consulta os registros privados
do MLflow, Optuna e SQLite para identificar cenários concluídos,
incompletos e possíveis lacunas.

Bancos, checkpoints e credenciais permanecem privados.
