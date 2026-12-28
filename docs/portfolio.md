# IndustrialVision AI · Portfólio técnico

**Rafael Tasinato** · Visão computacional, Machine Learning e engenharia de infraestrutura

## 1. Problema investigado

Como identificar defeitos superficiais em imagens industriais? O projeto utiliza o conjunto público KolektorSDD2 para classificar imagens em duas classes, com e sem defeito. As máscaras de referência permitem obter os rótulos e apoiar a inspeção visual. Os modelos recebem as imagens.

## 2. Investigação dos modelos

| Experimento | O que foi comparado |
|---|---|
| CNN do zero | Rede convolucional treinada com inicialização aleatória |
| VGG16 com Transfer Learning | Base pré-treinada no ImageNet e congelada |
| VGG16 do zero | Arquitetura VGG16 com inicialização aleatória |
| Controle opcional | VGG16 ImageNet com treinamento integral das camadas |

O controle opcional está disponível no notebook. A comparação entre as duas VGG16 principais altera tanto a inicialização quanto o congelamento da base, o que limita a atribuição do efeito exclusivamente ao Transfer Learning.

O protocolo documenta divisão estratificada, semente, preparação de imagens RGB de 224 × 224, aumento de dados e pesos de classes restritos ao treino. Inclui Adam, redução da taxa de aprendizado e parada antecipada. A seção de validação cruzada oferece controles de experimentação e integração opcional com Optuna.

## 3. Como interpretar os resultados

Na avaliação dos dois modelos finais congelados, o teste oficial continha 894 imagens sem defeito e 110 com defeito.

| Métrica | VGG16 ImageNet congelada | VGG16 do zero |
|---|---:|---:|
| AP | 79,13% | 82,23% |
| Precisão | 56,41% | 81,37% |
| Recall | 80,00% | 75,45% |
| F1 | 66,17% | 78,30% |
| MCC | 0,6242 | 0,7581 |

| Modelo | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| ImageNet congelada | 826 | 68 | 22 | 88 |
| Do zero | 875 | 19 | 27 | 83 |

AP resume a relação entre precisão e recall ao variar o limiar. Precisão indica quantos alertas de defeito estavam corretos. Recall indica quantos defeitos foram detectados. F1 combina precisão e recall. MCC considera as quatro contagens da matriz de confusão.

A VGG16 do zero teve maior AP, precisão, F1 e MCC. A versão congelada detectou cinco defeitos adicionais e produziu 49 falsos positivos adicionais. Em uma inspeção industrial, a decisão depende do custo de perder um defeito e do custo de revisar um alarme.

O teste oficial já havia sido consultado anteriormente. Os resultados são exploratórios e exigem validação em dados inéditos para confirmar a generalização. Os números históricos do notebook e do início do README pertencem a outras execuções. Consulte a [avaliação final](final-evaluation.md).

## 4. Engenharia e rastreabilidade

| Área | Aplicação no projeto |
|---|---|
| MLOps | MLflow para rastreabilidade, Optuna para busca de hiperparâmetros e SQLite para os registros |
| Dados | Catálogo de arquivos, checksums SHA-256, verificação de integridade e cache seletivo |
| IaC | Ansible para provisionamento, validação, backup e restauração |
| Ambiente | Colab para computação e Drive autorizado para persistência, com bancos ativos no disco local |
| CI/CD | GitHub Actions com pytest, ansible-lint e validação estática de notebooks |
| DevSecOps | Gitleaks, TruffleHog, Bandit, pip-audit e verificação de notebooks |

A arquitetura documenta os três bancos de datasets, Optuna e MLflow e a recuperação por backups. A infraestrutura foi homologada em sessão CPU conforme a [sessão 2](homologacao-sessao2.md). A exceção temporária de dependência está descrita em [security-pillow.md](security-pillow.md).

O projeto demonstra experimentação e automação em ambiente de pesquisa. Não há evidência de implantação em uma linha industrial ou serviço de inferência em produção.

## 5. Como explorar

1. Abra o [notebook principal](../KolektorSDD2_DIO_Comparativo.ipynb) para consultar a metodologia, as seções de treinamento, Grad-CAM e métricas.
2. Leia a [arquitetura](architecture.md) e a [avaliação final](final-evaluation.md).
3. Para verificar a infraestrutura localmente, instale `requirements-infra.txt` e execute `pytest -v` e `ansible-lint ansible/` com dados sintéticos.
4. O notebook mantém a autorização de treinamento desativada por padrão. A reprodução completa da inferência final depende dos artefatos privados autorizados e da verificação de seus hashes.

A entrega acadêmica permanece na branch [entrega-dio](https://github.com/Tasinato/kolektor-sdd2-transfer-learning/tree/entrega-dio). A `main` reúne a investigação técnica ampliada.
