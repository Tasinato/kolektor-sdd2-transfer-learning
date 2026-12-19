# KolektorSDD2 — Transfer Learning para inspeção visual industrial

> Projeto prático do desafio **Treinamento de Redes Neurais com Transfer Learning**, da DIO.  
> Autor: **Rafael Tasinato** · [GitHub](https://github.com/Tasinato)

**Status:** experimento em execução no Google Colab. A obtenção e a preparação dos dados foram concluídas; a avaliação final ainda está pendente. Na última verificação, a CNN de referência havia concluído as 10 épocas, e o modelo C estava em treinamento na CPU.

## 1. Contexto e objetivo

O controle de qualidade industrial pode se beneficiar de técnicas de visão computacional para identificar superfícies com possíveis defeitos. Este projeto aplica aprendizado profundo à classificação binária de imagens industriais, substituindo o exemplo de gatos e cachorros do desafio por duas classes de interesse:

- `sem_defeito` (0)
- `com_defeito` (1)

O objetivo é investigar se uma rede VGG16 pré-treinada no ImageNet, utilizada como extratora de características, oferece vantagens frente ao treinamento a partir de pesos aleatórios, em desempenho preditivo e custo computacional.

Este é um **experimento educacional de classificação visual**, não um método certificado de inspeção de estruturas nem uma validação específica para tubos ou componentes navais.

## 2. Banco de dados

Foi utilizado o **Kolektor Surface-Defect Dataset 2 (KolektorSDD2)**, disponibilizado pelo ViCoS Lab. As imagens industriais possuem anotações espaciais oficiais dos defeitos.

- [Página oficial e download](https://www.vicos.si/resources/kolektorsdd2/)
- [Licença do conjunto de dados: CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- Referência complementar consultada durante a busca por bases industriais: [MVIT_metal_datasets](https://github.com/clovermini/MVIT_metal_datasets) (não foi a fonte do dataset utilizado).

O download e a extração foram realizados no Colab. Cada imagem canônica é associada à máscara correspondente (`<identificador>_GT.png`). A classe positiva é atribuída quando a máscara apresenta pixels de defeito; uma máscara vazia representa a classe negativa.

### Auditoria dos arquivos extras

O relatório inicial identificou dois arquivos com o sufixo `(copy)` no conjunto de treinamento:

| Arquivo extra | Tipo identificado pela nomenclatura | Original esperado |
|---|---|---|
| `train/10301 (copy).png` | Imagem extra | `train/10301.png` |
| `train/10301_GT (copy).png` | Máscara extra | `train/10301_GT.png` |

A regra inicial identificava erroneamente a máscara extra como uma imagem sem máscara, porque seu nome não terminava diretamente em `_GT`. Os dois arquivos já estavam excluídos da seleção e não foram apagados; a contagem de pares validada coincide com a divisão oficial. O código de pareamento foi corrigido para distinguir cópias de imagens e máscaras, auditar pares canônicos ausentes e comparar SHA-256 com os originais esperados. A nova auditoria foi validada com dados sintéticos; sua execução no dataset real permanece pendente até o término do treinamento atual. Não se afirma ainda que os arquivos extras sejam duplicatas byte a byte.

| Conjunto | Sem defeito | Com defeito | Total |
|---|---:|---:|---:|
| Treinamento oficial | 2.085 | 246 | 2.331 |
| Teste oficial | 894 | 110 | 1.004 |
| **Total** | **2.979** | **356** | **3.335** |

As máscaras **não são entradas da rede classificadora**: elas fornecem os rótulos binários e, posteriormente, uma referência espacial para a análise Grad-CAM.

## 3. Metodologia experimental

1. Baixar o dataset oficial, verificar pareamento imagem/máscara e classes, e auditar arquivos extras pela nomenclatura e pelo hash SHA-256.
2. Verificar duplicatas exatas por hash e evitar sobreposição de imagens idênticas entre os subconjuntos.
3. Preservar a divisão oficial de teste. Subdividir somente o treino oficial, de forma estratificada, em 80% para treino e 20% para validação.
4. Redimensionar as imagens com preenchimento para 224 × 224, preservando a proporção original; utilizar dados RGB e pré-processamento adequado à arquitetura.
5. Utilizar o conjunto de treinamento para estimar pesos de classe e reduzir a influência do desequilíbrio; aplicar transformações de aumento de dados apenas durante o treinamento.
6. Treinar três modelos com o mesmo protocolo de dados e avaliar todos no teste reservado.
7. Interpretar o modelo transferido com Grad-CAM e confrontar visualmente as regiões salientadas com as máscaras oficiais.

### Divisão efetivamente utilizada

| Subconjunto | Sem defeito | Com defeito | Total |
|---|---:|---:|---:|
| Treino | 1.667 | 197 | 1.864 |
| Validação | 418 | 49 | 467 |
| Teste | 894 | 110 | 1.004 |
| **Total** | **2.979** | **356** | **3.335** |

Não foi encontrada sobreposição de duplicatas exatas entre os conjuntos na verificação realizada. Os pesos de classe aproximados são 0,559 (negativa) e 4,731 (positiva), obtidos a partir do treino.

## 4. Arquiteturas e estratégias de treinamento comparadas

O experimento utiliza três modelos de classificação binária, todos com saída **Softmax de dois neurônios** (classes `sem_defeito` e `com_defeito`). Os pesos das novas camadas densas são inicializados aleatoriamente; nenhum classificador treinado é compartilhado entre os modelos.

| Modelo | Arquitetura | Inicialização da base | Inicialização do classificador | Estratégia de treinamento | Parâmetros totais | Parâmetros treináveis |
|---|---|---|---|---|---:|---:|
| A — CNN de referência | CNN própria com 4 blocos convolucionais | Aleatória | Aleatória | Todas as camadas treináveis, sem Transfer Learning | 249.218 | 249.218 |
| B — VGG16 com Transfer Learning | VGG16 sem classificador original + cabeça binária própria | ImageNet | Aleatória | Base convolucional congelada; somente a nova cabeça é treinada | 14.747.650 | 32.962 |
| C — VGG16 do zero | Mesma arquitetura de B, com instância independente | Aleatória (`weights=None`) | Aleatória | Base e cabeça treinadas integralmente, sem Transfer Learning | 14.747.650 | 14.747.650 |

Os números correspondem à arquitetura implementada no notebook e não são resultados de desempenho. No modelo B, 14.714.688 parâmetros da base convolucional permanecem congelados.

### Modelo A — CNN de referência (baseline)

- Quatro blocos Conv2D (32, 64, 128 e 128 filtros, kernels 3 × 3, ReLU e MaxPooling).
- Global Average Pooling, Dropout de 30%, Dense(64, ReLU) e Dense(2, Softmax).
- Entrada RGB normalizada para [0, 1].
- Treinamento integral a partir de pesos aleatórios.

### Modelo B — VGG16 com Transfer Learning (extração de características)

- Base convolucional VGG16 de 13 camadas convolucionais, carregada com `weights='imagenet'` e `include_top=False`.
- A base permanece congelada (`trainable=False`).
- Nova cabeça: Global Average Pooling → Dropout(0,3) → Dense(64, ReLU) → Dense(2, Softmax).
- Treina exclusivamente os parâmetros da cabeça. Trata-se de **extração de características com Transfer Learning**, não de fine-tuning da base.

### Modelo C — VGG16 sem Transfer Learning

- A mesma arquitetura convolucional e a mesma estrutura da cabeça do modelo B, porém criadas como uma instância independente.
- Base convolucional inicializada com `weights=None` e cabeça também inicializada aleatoriamente. Não são reutilizados os pesos treinados de B.
- Todas as camadas com pesos são treináveis, incluindo a base convolucional.

Nos modelos B e C é utilizado o mesmo pré-processamento `keras.applications.vgg16.preprocess_input` (entrada RGB com valores de 0 a 255, conversão para BGR e subtração das médias de canais utilizadas no ImageNet).

### Interpretação da comparação

- **A × B:** compara uma CNN simples treinada do zero com uma VGG16 pré-treinada utilizada como extratora de características. Arquitetura, inicialização, pré-processamento e estratégia de treinamento diferem.
- **B × C:** compara duas estratégias usando a mesma arquitetura (Transfer Learning com base congelada versus treinamento integral a partir de pesos aleatórios). **Não isola exclusivamente o efeito da inicialização**, pois o congelamento também muda.
- Para isolar o efeito dos pesos do ImageNet, seria necessário um experimento adicional com VGG16 inicializada no ImageNet e integralmente treinável, comparada à VGG16 aleatória também integralmente treinável.

### Configuração efetivamente utilizada nesta execução

| Configuração | Valor |
|---|---|
| Entrada | 224 × 224 × 3 (RGB; proporção preservada com preenchimento) |
| Batch size | 16 |
| Épocas máximas por modelo | 10 |
| Otimizador | Adam, fixado para os três modelos |
| Learning rate | 0,001 |
| Função de perda | Sparse Categorical Crossentropy |
| Semente aleatória | 42 |
| Early Stopping | Monitor: `val_loss`; paciência: 3 épocas; restauração dos melhores pesos |
| Aumento de dados | Reflexão horizontal e rotação aleatória (até aproximadamente ±9°), somente no treino |
| Pesos de classe | Aproximadamente 0,559 para sem defeito e 4,731 para com defeito; estimados no treino |
| Ambiente observado | Google Colab / Python / TensorFlow 2.22.0 / Keras |
| Dispositivo observado | CPU; nenhuma GPU detectada (`GPU: []`) |

O Adam é uma escolha inicial controlada, **não um otimizador comprovadamente ótimo** para este dataset. Uma comparação com SGD, RMSprop e AdamW, ou uma busca com Optuna, constitui uma etapa experimental adicional e ainda não foi executada. A seleção nessa etapa deverá usar apenas a validação, preservando o teste oficial para avaliação final.

## 5. Avaliação

A seleção e o acompanhamento do treinamento usam a validação; o teste oficial é reservado à avaliação final. A distribuição de classes é desequilibrada: um classificador que previsse sempre a classe negativa acertaria 894/1.004 = **89,04%** das imagens de teste, sem detectar defeito algum. Por isso, acurácia isolada é insuficiente.

Serão apresentados:

- Acurácia no teste e curvas de acurácia por época (treino e validação).
- Curvas da função de perda (loss).
- Acurácia balanceada, precisão, recall e F1-score por classe, macro-F1 e matrizes de confusão.
- Average Precision (AP) e curvas Precision–Recall para a classe minoritária.
- Tempo de treinamento, épocas executadas, parâmetros totais e treináveis.
- Visualizações Grad-CAM sobre as imagens e respectivas máscaras.

O recall da classe positiva merece atenção particular: falsos negativos correspondem a imagens com defeito classificadas como sem defeito. Macro-F1 atribui peso igual às duas classes.

### Resultados finais

| Modelo | Acurácia | Acurácia balanceada | Precisão (defeito) | Recall (defeito) | F1 (sem defeito) | F1 (defeito) | Macro-F1 | AP | Tempo | Épocas | Parâmetros totais | Parâmetros treináveis |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | — | — | — | — | — | — | — | — | — | — | — | — |
| B | — | — | — | — | — | — | — | — | — | — | — | — |
| C | — | — | — | — | — | — | — | — | — | — | — | — |

Os campos acima serão preenchidos exclusivamente após a execução e avaliação efetivas. Não representam valores estimados.
Veja o [registro de resultados](results/README.md).

## 6. Interpretabilidade: Grad-CAM

O Grad-CAM utiliza gradientes relacionados à classe de interesse para gerar um mapa de relevância espacial a partir de uma camada convolucional. No experimento, será aplicado ao modelo B para investigar regiões que influenciam a previsão de defeito. A sobreposição do mapa com a imagem e a máscara oficial auxilia na análise de concordância visual.

O mapa de relevância é uma explicação aproximada da classificação e **não equivale a uma máscara de segmentação**. Uma análise quantitativa de IoU/Dice exigiria a definição de um protocolo explícito de limiarização e avaliação.

## 7. Como reproduzir

1. Abra o notebook do projeto no [Google Colab](https://colab.research.google.com/).
2. Utilize o notebook `KolektorSDD2_Transfer_Learning.ipynb`, que será incorporado ao repositório após a consolidação da versão executada.
3. Configure o ambiente de execução, monte o Google Drive quando solicitado e execute as células de preparação dos dados.
4. Execute os modelos A, B e C na ordem especificada, preservando os pesos e históricos de cada modelo.
5. Execute a avaliação e a comparação Grad-CAM.

As imagens e os pesos de rede não serão redistribuídos neste repositório. Obtenha o dataset na página oficial e observe sua licença. Para repetir a medição de tempo, registre também o dispositivo e as versões das bibliotecas utilizadas; alterar CPU/GPU ou batch size pode afetar a comparação. A VGG16 treinada integralmente é computacionalmente mais exigente: recomenda-se GPU para novas execuções e o mesmo tipo de dispositivo para os três modelos quando comparar tempos. Não se deve trocar o dispositivo durante uma execução sem registrar a alteração.

## 8. Organização do repositório

- `README.md`: documentação técnica e metodologia.
- `notebooks/`: notebook experimental (publicação pendente).
- `results/`: registro de métricas, gráficos e artefatos de avaliação.
- `images/`: capturas e visualizações relevantes, observadas as permissões do dataset.
- `.gitignore`: exclusão de dados locais, arquivos grandes e temporários.

## 9. Aprendizados e próximos passos

- [x] Seleção de um dataset industrial com anotações e divisão oficial.
- [x] Validação dos dados, estratificação e tratamento do desequilíbrio.
- [x] Implementação do protocolo comparativo em Python / Keras.
- [ ] Concluir os três treinamentos.
- [ ] Consolidar resultados do teste e curvas de aprendizagem.
- [ ] Interpretar o modelo com Grad-CAM em relação às máscaras oficiais.
- [ ] Publicar o notebook e a análise final.
- [ ] Entregar o link na plataforma DIO.

## 10. Referências

1. BOŽIČ, J.; TABERNIK, D.; SKOČAJ, D. *Mixed supervision for surface-defect detection: from weakly to fully supervised learning*. Computers in Industry, v. 129, 103459, 2021. [DOI: 10.1016/j.compind.2021.103459](https://doi.org/10.1016/j.compind.2021.103459).
2. SIMONYAN, K.; ZISSERMAN, A. *Very Deep Convolutional Networks for Large-Scale Image Recognition*. 2014. [arXiv:1409.1556](https://arxiv.org/abs/1409.1556).
3. SELVARAJU, R. R. et al. *Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization*. 2017. [arXiv:1610.02391](https://arxiv.org/abs/1610.02391).
4. Keras. [Transfer learning & fine-tuning](https://keras.io/guides/transfer_learning/).
5. Scikit-learn. [Common pitfalls and recommended practices](https://scikit-learn.org/stable/common_pitfalls.html).
6. ML4A GUIDES. [Notebook de Transfer Learning indicado no desafio da DIO](https://colab.research.google.com/github/kylemath/ml4a-guides/blob/master/notebooks/transfer-learning.ipynb).

---
Projeto educacional | Rafael Tasinato
