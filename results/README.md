# Resultados do teste oficial

[Voltar ao projeto](../README.md) · [Tabela completa](metricas.csv)

Execução de 21/12/2026 no Colab com GPU T4. A decisão usa a classe com maior saída do softmax. As contagens abaixo consideram a presença de defeito como classe positiva.

| Modelo | Defeitos detectados | Defeitos perdidos | Alarmes falsos | Peças sem defeito classificadas corretamente |
|---|---:|---:|---:|---:|
| CNN do zero | 0 | 110 | 0 | 894 |
| VGG16 congelada | 79 | 31 | 42 | 852 |
| VGG16 do zero | 73 | 37 | 51 | 843 |

![Matrizes de confusão](matrizes.png)

A VGG16 congelada sinalizou 121 imagens, das quais 79 tinham defeito, uma precisão de 65,29%. Os 31 defeitos perdidos representam 28,18% dos casos positivos. Se o custo de deixar um defeito passar for elevado, uma próxima etapa é escolher um limiar na validação e medir o efeito sobre os alarmes falsos em dados independentes.

![Precisão e recall](precisao_recall.png)

## Treinamento e seleção de pesos

| Modelo | Melhor época | Épocas executadas | Parâmetros treináveis | Macro-F1 |
|---|---:|---:|---:|---:|
| A | 1 | 11 | 249.218 | 47,10% |
| B | 16 | 26 | 32.962 | 82,15% |
| C | 7 | 17 | 14.747.650 | 78,72% |

O modelo C teve a menor perda de validação (0,3396), enquanto B obteve a maior AP no teste. A perda mede a qualidade das probabilidades atribuídas às classes e a AP avalia a ordenação dos exemplos pelo escore de defeito.

![Curvas de treino e validação](curvas.png)

![Taxas de aprendizagem](taxas.png)

![Desempenho e duração](comparacao.png)

## Inspeção visual com Grad-CAM

Cada linha mostra a imagem, a máscara oficial sobreposta e as regiões associadas ao escore de defeito da VGG16 congelada. Os quatro exemplos foram sorteados por classe com semente 42. A comparação é qualitativa e não comprova a precisão da localização.

![Grad-CAM e máscaras de referência](gradcam.png)

Imagens adaptadas do [KolektorSDD2](https://www2.vicos.si/resources/kolektorsdd2/), ViCoS Lab e Kolektor Group, sob [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## Auditoria complementar sem retreinamento

| Modelo | Especificidade | MCC |
|---|---:|---:|
| A · CNN do zero | 100.00% | 0.0000 |
| B · VGG16 congelada | 95.30% | 0.6439 |
| C · VGG16 do zero | 94.30% | 0.5758 |

Execute somente a seção 9 do notebook: cálculo em Python puro, testes de casos extremos, validação com Scikit-learn e gráfico complementar com Matplotlib. Não requer GPU, dataset ou retreinamento. As métricas originais, incluindo AP, permanecem inalteradas. Precisão e MCC indefinidos recebem zero por convenção.

Referências: [Matthews (1975)](https://doi.org/10.1016/0005-2795(75)90109-9), [Fawcett (2006)](https://doi.org/10.1016/j.patrec.2005.10.010), [Sokolova e Lapalme (2009)](https://doi.org/10.1016/j.ipm.2009.03.002), [Saito e Rehmsmeier (2015)](https://doi.org/10.1371/journal.pone.0118432), [Chicco e Jurman (2020)](https://doi.org/10.1186/s12864-019-6413-7).
