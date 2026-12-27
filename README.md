# Transfer Learning — Entrega DIO

**Rafael Tasinato**

Branch exclusiva para a entrega do desafio de Transfer Learning, com escopo didático e resultados históricos preservados.

## Notebook de entrega

- [Notebook com código e resultados](Entrega_DIO_Transfer_Learning.ipynb)
- [Abrir no Google Colab](https://colab.research.google.com/github/Tasinato/kolektor-sdd2-transfer-learning/blob/entrega-dio/Entrega_DIO_Transfer_Learning.ipynb)

## Objetivo

Comparar CNN treinada do zero, VGG16 pré-treinada no ImageNet com base congelada (Feature Extraction) e VGG16 treinada do zero na classificação de defeitos superficiais do KolektorSDD2.

## Resultados históricos

| Modelo | Acurácia | Recall de defeitos | Defeitos detectados |
|---|---:|---:|---:|
| CNN do zero | 89,04% | 0,00% | 0/110 |
| VGG16 congelada | 92,73% | 71,82% | 79/110 |
| VGG16 do zero | 91,24% | 66,36% | 73/110 |

A VGG16 congelada detectou seis defeitos a mais, gerou nove falsos positivos a menos e reduziu o tempo de treinamento em 33,6% frente à VGG16 do zero. Resultados de uma execução histórica, sem inferência confirmatória.

## Continuidade: investigação profissional

A [branch main](https://github.com/Tasinato/kolektor-sdd2-transfer-learning/tree/main) mantém a investigação ampliada, colocando conteúdos complementares das aulas em prática: métricas de classificação, desbalanceamento, augmentation, validação cruzada, Optuna, análise estatística, GPU e MLflow. [Consultar notebook de investigação](https://github.com/Tasinato/kolektor-sdd2-transfer-learning/blob/main/KolektorSDD2_DIO_Comparativo.ipynb). As extensões ainda requerem validação em execução.

Esta branch não pretende substituir a investigação nem apresentar resultados ainda não obtidos. O notebook original permanece como registro histórico.
