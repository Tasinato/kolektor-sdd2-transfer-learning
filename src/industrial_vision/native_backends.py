"""Inicialização e validação nativa de Optuna RDBStorage e MLflow SQLite backend.

Garante que `optuna.db` e `mlflow.db` possuam simultaneamente:
- As tabelas nativas oficiais do Optuna / MLflow (alembic_version + schemas oficiais).
- As tabelas complementares de rastreabilidade (`sql/optuna/`, `sql/mlflow/`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

from .db import integrity_check


def bootstrap_optuna_storage(db_path: Path) -> Dict[str, object]:
    """Inicializa o schema oficial do Optuna via `RDBStorage` em `optuna.db`."""
    import optuna

    db_path.parent.mkdir(parents=True, exist_ok=True)
    storage_url = f"sqlite:///{db_path.resolve()}"
    storage = optuna.storages.RDBStorage(url=storage_url)
    ok, detail = integrity_check(db_path)
    if not ok:
        raise RuntimeError(f"Integridade falhou após bootstrap Optuna: {detail}")
    return {
        "backend": "optuna.storages.RDBStorage",
        "optuna_version": optuna.__version__,
        "storage_url": f"sqlite:///{db_path.name}",
        "schema_version": storage.get_current_version(),
        "integrity": detail,
    }


def bootstrap_mlflow_storage(db_path: Path) -> Dict[str, object]:
    """Executa as migrações nativas do MLflow no backend SQLite `mlflow.db`."""
    import mlflow
    from mlflow.tracking import MlflowClient

    db_path.parent.mkdir(parents=True, exist_ok=True)
    tracking_uri = f"sqlite:///{db_path.resolve()}"
    client = MlflowClient(tracking_uri=tracking_uri)
    experiments = client.search_experiments()
    ok, detail = integrity_check(db_path)
    if not ok:
        raise RuntimeError(f"Integridade falhou após bootstrap MLflow: {detail}")
    return {
        "backend": "mlflow.tracking.MlflowClient",
        "mlflow_version": mlflow.__version__,
        "tracking_uri": f"sqlite:///{db_path.name}",
        "experiments_count": len(experiments),
        "integrity": detail,
    }
