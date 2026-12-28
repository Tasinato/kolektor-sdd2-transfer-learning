# Arquitetura Cloud-First — IndustrialVision AI

## Visão Geral

Toda a infraestrutura opera integralmente em nuvem (sem dependência de computador pessoal ou WSL2), separando **armazenamento persistente** (Google Drive) de **computação e bancos ativos** (VM do Google Colab Pro).

```mermaid
flowchart TB
    subgraph GH["GitHub & CI/CD"]
        REPO["Repositório Git\n(feat/cloud-dataset-infrastructure)"]
        GHA["GitHub Actions\npytest · ansible-lint · nbformat"]
    end

    subgraph COLAB["Google Colab Pro (VM Efêmera)"]
        NB["KolektorSDD2_DIO_Comparativo.ipynb\n(Fase 0 + Experimento)"]
        ANS["Ansible (connection: local)\n6 Roles Idempotentes"]
        DB_LOCAL["SQLite Ativos (/content/databases/)\ndatasets.db · optuna.db · mlflow.db"]
        CACHE["Cache SSD Local\n(/content/data_cache/)"]
    end

    subgraph DRIVE["Google Drive (Persistente e Privado)"]
        DATA["MachineLearning/datasets/\nkolektor_sdd2/ · cats_vs_dogs/"]
        BKP["MachineLearning/databases/\nBackups Versionados + SHA-256"]
        ART["experiments/ · models/ · checkpoints/\nreports/ · backups/ · logs/"]
    end

    REPO --> NB
    GHA -.->|"dados sintéticos (CI)"| REPO
    NB --> ANS
    ANS --> DB_LOCAL
    ANS --> DRIVE
    DATA -->|"sync seletivo"| CACHE
    DB_LOCAL -->|"SQLite Backup API + SHA-256"| BKP
    BKP -->|"Restauração automática"| DB_LOCAL
    NB --> ART
```

## Princípios de Engenharia

1. **Google Drive não atua como servidor SQLite ativo:** evita corrupção por locks distribuídos e latência de I/O.
2. **Imagens permanecem como arquivos:** o SQLite armazena apenas metadados, caminhos relativos, checksums SHA-256 e proveniência (zero BLOBs).
3. **Proteção contra perda de backups:** backups vazios ou corrompidos são rejeitados automaticamente antes de sobrescrever o histórico válido.
4. **Anti-Leakage por construção:** Data Augmentation e Oversampling são restritos ao conjunto de treinamento; validação e teste permanecem independentes.
5. **Privacidade:** zero credenciais, tokens, IDs privados do Drive ou bancos pessoais versionados no GitHub.
