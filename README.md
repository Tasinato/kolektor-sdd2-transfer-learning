# DIO — Cálculo de Métricas de Avaliação de Aprendizado

**Rafael Tasinato**

[Notebook de entrega](Metricas_Avaliacao_Cats_vs_Dogs_KolektorSDD2.ipynb) · [Abrir no Colab](https://colab.research.google.com/github/Tasinato/kolektor-sdd2-transfer-learning/blob/entrega-dio/Metricas_Avaliacao_Cats_vs_Dogs_KolektorSDD2.ipynb)

Cálculo em Python puro de sensibilidade, especificidade, acurácia, precisão e F1, com validação scikit-learn, gráficos, Balanced Accuracy e MCC. Utiliza resultados históricos do KolektorSDD2; não requer GPU nem retreinamento. A CNN obteve 89,04% de acurácia sem detectar defeitos; a VGG16 congelada detectou 79/110.

## Continuidade da formação

- [Entrega 1 — Transfer Learning (Cats vs. Dogs)](https://github.com/Tasinato/cats-vs-dogs-transfer-learning/tree/main).
- [Investigação profissional na main](https://github.com/Tasinato/kolektor-sdd2-transfer-learning/tree/main): aplicação integrada das demais aulas, com balanceamento, validação cruzada, Optuna, análise estatística e MLflow, ainda em validação.

Os notebooks de treinamento anteriores permanecem apenas como registros históricos. Para este desafio, execute exclusivamente o notebook de métricas.

## Comparação entre datasets
O notebook compara agora os resultados históricos de Cats vs. Dogs (500 gatos e 500 cães) e KolektorSDD2 (894 normais e 110 defeitos), com matrizes absolutas e normalizadas, métricas individuais e erros. Full Fine-Tuning disponível apenas em Cats vs. Dogs. Não há novo treinamento.
