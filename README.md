# Transfer Learning para detecção de defeitos superficiais

**Rafael Tasinato** · [GitHub](https://github.com/Tasinato) · Desafio de Transfer Learning da DIO

A VGG16 pré-treinada no ImageNet com a base congelada identificou **79 dos 110 defeitos** do teste oficial do KolektorSDD2. Em comparação com a mesma arquitetura treinada do zero, detectou seis defeitos a mais, gerou nove alarmes falsos a menos e reduziu o tempo de treinamento em 33,6%.

[Notebook executado](KolektorSDD2_DIO_Comparativo.ipynb) · [Resultados detalhados](results/README.md) · [Métricas em CSV](results/metricas.csv)

## Explore o portfólio

[Guia técnico do IndustrialVision AI](docs/portfolio.md) reúne o problema, os modelos, os resultados, a arquitetura de MLOps, IaC e DevSecOps e os passos para explorar o projeto.

## Como os modelos se comparam?

| Modelo | Acurácia | AP | Recall de defeitos | F1 de defeitos | Treino |
|---|---:|---:|---:|---:|---:|
| A · CNN do zero | 89,04% | 39,19% | 0,00% | 0,00% | 147,7 s |
| B · VGG16 congelada | **92,73%** | **74,77%** | **71,82%** | **68,40%** | 353,3 s |
| C · VGG16 do zero | 91,24% | 69,88% | 66,36% | 62,39% | 532,0 s |

A CNN classificou todas as imagens como sem defeito. Como 894 das 1.004 imagens pertencem a essa classe, a acurácia de 89,04% esconde a perda de todos os defeitos. Por isso, a avaliação prioriza o recall, que mede a fração de defeitos identificados, e a precisão média (AP), que resume a relação entre precisão e recall ao variar o limiar.

![Curvas de precisão e recall dos três modelos](results/precisao_recall.png)

## Dados e protocolo

O desafio substitui o exemplo de gatos e cachorros pela classificação de imagens industriais em duas classes, com e sem defeito. As máscaras oficiais determinam os rótulos e servem de referência visual para o Grad-CAM. As redes recebem apenas as imagens.

| Conjunto | Sem defeito | Com defeito | Total |
|---|---:|---:|---:|
| Treino | 1.667 | 197 | 1.864 |
| Validação | 418 | 49 | 467 |
| Teste oficial | 894 | 110 | 1.004 |

A divisão estratificada de treino e validação usou a semente 42. A auditoria excluiu da seleção uma cópia da imagem 10301 e sua máscara, ambas idênticas aos originais. A verificação por SHA-256 não encontrou imagens idênticas entre os conjuntos.

- Imagens RGB de 224 × 224 pixels com proporção preservada e preenchimento.
- Aumento de dados e cálculo dos pesos das classes restritos ao treino.
- Adam com taxa inicial de 0,0001, lotes de 16 imagens e dropout de 0,3.
- Até 50 épocas, redução da taxa após três épocas sem melhora e parada após dez. A menor perda de validação define os pesos usados no teste.

## Como reproduzir no Google Colab

1. Para consultar os resultados, abra o notebook executado no GitHub. As saídas estão incorporadas.
2. Para uma nova execução, importe o arquivo .ipynb no [Colab](https://colab.research.google.com/), selecione uma GPU e mantenha INCLUIR_D desativado.
3. Execute as células em ordem. O notebook baixa o ZIP oficial e salva os resultados em `/content/KolektorSDD2/DIO_comparativo`. Baixe os arquivos desejados antes de encerrar a sessão.

A versão pública usa o armazenamento temporário do Colab. As métricas e os gráficos vêm da execução original, com os caminhos privados removidos das saídas.

A execução registrada usou uma NVIDIA T4 e TensorFlow 2.22.0. O tempo varia conforme o ambiente.

## Limites e fontes

A comparação entre B e C altera a inicialização e o congelamento da base ao mesmo tempo. O experimento opcional D permitiria comparar as inicializações com ambas as bases treináveis. Esta execução usou uma única semente e o teste oficial já havia sido consultado anteriormente. A aplicação em outra linha industrial exigiria validação independente.

- Božič, Tabernik e Skočaj (2021). [KolektorSDD2, ViCoS Lab e Kolektor Group](https://www2.vicos.si/resources/kolektorsdd2/). Dados e exemplos visuais sob [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). As imagens de exemplo foram redimensionadas e receberam sobreposições para análise.
- Simonyan e Zisserman (2015). [VGG16](https://arxiv.org/abs/1409.1556).
- Selvaraju et al. (2017). [Grad-CAM](https://doi.org/10.1109/ICCV.2017.74).
- [Tutorial de Transfer Learning indicado pela DIO](https://github.com/kylemath/ml4a-guides/blob/master/notebooks/transfer-learning.ipynb).

## Auditoria complementar sem retreinamento

| Modelo | Especificidade | MCC |
|---|---:|---:|
| A · CNN do zero | 100.00% | 0.0000 |
| B · VGG16 congelada | 95.30% | 0.6439 |
| C · VGG16 do zero | 94.30% | 0.5758 |

Execute somente a seção 9 do notebook: cálculo em Python puro, testes de casos extremos, validação com Scikit-learn e gráfico complementar com Matplotlib. Não requer GPU, dataset ou retreinamento. As métricas originais, incluindo AP, permanecem inalteradas. Precisão e MCC indefinidos recebem zero por convenção.

Referências: [Matthews (1975)](https://doi.org/10.1016/0005-2795(75)90109-9), [Fawcett (2006)](https://doi.org/10.1016/j.patrec.2005.10.010), [Sokolova e Lapalme (2009)](https://doi.org/10.1016/j.ipm.2009.03.002), [Saito e Rehmsmeier (2015)](https://doi.org/10.1371/journal.pone.0118432), [Chicco e Jurman (2020)](https://doi.org/10.1186/s12864-019-6413-7).


## Protocolo experimental ampliado

As métricas acima são históricas (T4), não resultados da configuração atual. O notebook inclui preflight obrigatório, autorização desativada por padrão, teste sintético de integração, CV estratificada, controles independentes de augmentation e pesos, resolução configurável, Optuna SQLite com pruning e timeout, predições por imagem, seleção final opcional por AP média e exportação ZIP. O teste oficial já foi consultado; comparações são exploratórias. A retomada requer restaurar a pasta da execução; não retoma épocas interrompidas. O arquivo requirements-lock.txt registra versões instaladas, não impõe versões previamente validadas. Nenhum novo resultado foi produzido.

Referências: [Lemaître et al.](https://jmlr.org/papers/v18/16-365.html), [Akiba et al.](https://doi.org/10.1145/3292500.3330701), [Virtanen et al.](https://doi.org/10.1038/s41592-019-0686-2), [Varma e Simon](https://doi.org/10.1186/1471-2105-7-91), [MLflow](https://mlflow.org/docs/latest/).

## Infraestrutura Cloud-First (IaC com Ansible, SQLite e CI/CD)

A branch `feat/cloud-dataset-infrastructure` adiciona a camada completa de Engenharia de Dados e MLOps 100% em nuvem (Google Colab Pro + Google Drive + Ansible + SQLite + GitHub Actions), preservando integralmente os resultados históricos e sem modificar a branch `entrega-dio`.

### Componentes implementados
- **Ansible (`ansible/`):** inventários (`colab.yml`, `ci.yml`), 6 roles idempotentes (`drive_structure`, `python_deps`, `sqlite_dbs`, `dataset_integrity`, `db_backup`, `validation`) e playbooks (`site.yml`, `backup.yml`, `restore.yml`, `validate.yml`).
- **Três bancos SQLite independentes (`sql/`, `src/industrial_vision/db.py`):** `datasets.db`, `optuna.db` e `mlflow.db` operando localmente em `/content/databases/` com backups consistentes via SQLite Backup API, `PRAGMA integrity_check`, SHA-256, migrações versionadas, lock de concorrência e proteção contra sobrescrita por bancos vazios/corrompidos.
- **Pipeline de datasets (`src/industrial_vision/dataset_pipeline.py`):** catálogo, checagem de integridade, download condicional, preservação de originais, cache seletivo na VM e proveniência sem BLOBs.
- **Data Augmentation (`src/industrial_vision/augmentation.py`):** modo `online` (padrão) e `offline` auditável com controles independentes para *class weights*, *oversampling* e *augmentation*, além de proteção automática contra *Data Leakage*.
- **Notebook principal (`KolektorSDD2_DIO_Comparativo.ipynb`):** seção inicial **Fase 0 — Cloud Infrastructure as Code e Data Engineering** (etapas `0.1` a `0.12`).
- **CI/CD (`.github/workflows/ci.yml`):** executa `ansible-lint`, `pytest` (com dados sintéticos e armazenamento temporário) e validação estática dos notebooks.
- **Documentação técnica:** consulte [docs/architecture.md](docs/architecture.md) para o diagrama de arquitetura.

### Execução rápida dos testes de infraestrutura (sem GPU / sem dados privados)
```bash
pip install -r requirements-infra.txt
ansible-lint ansible/
pytest -v
```

## Avaliação dos modelos finais

A [avaliação final](docs/final-evaluation.md) compara os modelos congelados em 1.004 imagens. A VGG16 do zero obteve AP de 82,23% e F1 de 78,30%. A versão com transferência obteve recall de 80,00%. O teste já havia sido consultado anteriormente e os resultados são exploratórios.

A seção 12 do notebook registra os resultados e verifica as métricas derivadas das matrizes sem GPU. As métricas históricas acima pertencem a outras execuções.

## Git author identity

Before creating commits or exporting Git bundles, configure the local Git author identity.

Use git config --local to set the correct name and verified GitHub email.

Verify with git var GIT_AUTHOR_IDENT.

Preserve existing commits and release tags.
