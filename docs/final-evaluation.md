# Avaliação dos modelos finais

## Protocolo

Dois modelos VGG16 com pesos congelados foram avaliados em 1.004 imagens do teste oficial KolektorSDD2, sendo 894 normais e 110 com defeito. A classe positiva é defeito. O limiar usado foi 0,5. Os pesos não foram atualizados durante a avaliação.

O teste oficial já havia sido consultado em experimentos anteriores. Os resultados são comparativos e exploratórios. Uma confirmação independente exige um conjunto ainda não utilizado nas decisões de desenvolvimento.

## Resultados

| Métrica | VGG16 ImageNet congelada | VGG16 do zero |
|---|---:|---:|
| AP | 0,7913 | 0,8223 |
| Precisão | 0,5641 | 0,8137 |
| Recall | 0,8000 | 0,7545 |
| F1 | 0,6617 | 0,7830 |
| MCC | 0,6242 | 0,7581 |

## Matrizes de confusão

Linhas representam a classe real e colunas a classe prevista, na ordem normal, defeito.

| Modelo | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| ImageNet congelada | 826 | 68 | 22 | 88 |
| Do zero | 875 | 19 | 27 | 83 |

## Interpretação

A VGG16 do zero teve maior AP, precisão, F1 e MCC. A versão congelada detectou cinco defeitos adicionais, com 49 falsos positivos adicionais. O custo de deixar passar um defeito e o custo da inspeção adicional devem orientar a decisão operacional.

AP foi calculada a partir dos escores individuais. As outras métricas da tabela utilizam as previsões no limiar definido. Não se deve ajustar o limiar com base neste teste e apresentar o resultado como confirmação independente.

## Rastreabilidade e reprodução

A execução verificou os hashes dos pesos e do protocolo antes da inferência. Os relatórios detalhados e as predições por imagem foram gravados no armazenamento privado da execução. Pesos, caminhos pessoais e predições individuais não são publicados aqui.

A seção 12 do notebook verifica as métricas derivadas das contagens sem GPU. Para repetir a inferência, restaure os artefatos privados autorizados, valide os hashes registrados no protocolo e utilize a mesma preparação de imagens e configuração do executor final. AP requer os escores por imagem.
