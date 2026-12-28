"""Testes de compatibilidade nativa com Optuna RDBStorage e MLflow SQLite backend."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import optuna
from mlflow.tracking import MlflowClient

from industrial_vision.db import (
    apply_migrations,
    backup_database,
    integrity_check,
    restore_database,
)
from industrial_vision.native_backends import (
    bootstrap_mlflow_storage,
    bootstrap_optuna_storage,
)


def test_optuna_native_rdbstorage_create_resume_and_backup(infra_paths: dict[str, Path]) -> None:
    opt_db = infra_paths["local_db_dir"] / "optuna.db"
    backup_dir = infra_paths["backup_dir"]

    # 1. Migrações complementares + schema nativo do Optuna
    apply_migrations(opt_db, infra_paths["sql_dir"] / "optuna")
    info = bootstrap_optuna_storage(opt_db)
    assert info["integrity"] == "ok"

    # 2. Cria estudo sintético e executa 2 trials
    storage_url = f"sqlite:///{opt_db}"
    study = optuna.create_study(
        study_name="ci_smoke_study",
        storage=storage_url,
        direction="maximize",
        load_if_exists=True,
    )
    study.optimize(lambda t: 1.0 - t.suggest_float("lr", 1e-4, 1e-2, log=True), n_trials=2)
    assert len(study.trials) == 2

    # 3. Backup consistente e simulação de nova sessão (restauração)
    bkp = backup_database("optuna", opt_db, backup_dir)
    assert bkp["integrity"] == "ok"
    opt_db.unlink()
    restored = restore_database("optuna", backup_dir, opt_db)
    assert restored["restored"] is True

    # 4. Retoma o estudo na sessão restaurada e adiciona mais 1 trial
    resumed = optuna.load_study(study_name="ci_smoke_study", storage=storage_url)
    assert len(resumed.trials) == 2
    resumed.optimize(lambda t: 1.0 - t.suggest_float("lr", 1e-4, 1e-2, log=True), n_trials=1)
    assert len(resumed.trials) == 3

    # 5. Confirma coexistência de tabelas nativas e complementares
    with sqlite3.connect(opt_db) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table';")}
    assert {"studies", "trials", "study_registry", "trial_snapshots"}.issubset(tables)
    assert integrity_check(opt_db) == (True, "ok")


def test_mlflow_native_sqlite_backend_experiment_and_backup(infra_paths: dict[str, Path]) -> None:
    mlf_db = infra_paths["local_db_dir"] / "mlflow.db"
    backup_dir = infra_paths["backup_dir"]

    # 1. Migrações complementares + migrações nativas do MLflow
    apply_migrations(mlf_db, infra_paths["sql_dir"] / "mlflow")
    info = bootstrap_mlflow_storage(mlf_db)
    assert info["integrity"] == "ok"

    # 2. Cria experimento sintético e registra parâmetros/métricas
    tracking_uri = f"sqlite:///{mlf_db}"
    client = MlflowClient(tracking_uri=tracking_uri)
    exp_id = client.create_experiment("ci_smoke_experiment")
    run = client.create_run(experiment_id=exp_id)
    run_id = run.info.run_id
    client.log_param(run_id, "scenario", "synthetic_ci")
    client.log_metric(run_id, "ap", 0.7477)
    client.set_terminated(run_id, status="FINISHED")

    # 3. Backup consistente e simulação de nova sessão (restauração)
    bkp = backup_database("mlflow", mlf_db, backup_dir)
    assert bkp["integrity"] == "ok"
    mlf_db.unlink()
    restored = restore_database("mlflow", backup_dir, mlf_db)
    assert restored["restored"] is True

    # 4. Lê o experimento/run restaurado via MLflow oficial
    client_after = MlflowClient(tracking_uri=tracking_uri)
    fetched = client_after.get_run(run_id)
    assert fetched.data.params["scenario"] == "synthetic_ci"
    assert abs(fetched.data.metrics["ap"] - 0.7477) < 1e-6

    # 5. Confirma coexistência de tabelas nativas e complementares
    with sqlite3.connect(mlf_db) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table';")}
    assert {"experiments", "runs", "metrics", "params", "experiment_registry", "run_metadata"}.issubset(tables)
    assert integrity_check(mlf_db) == (True, "ok")


def test_requirements_infra_versions_are_pinned(repo_root: Path) -> None:
    req = (repo_root / "requirements-infra.txt").read_text(encoding="utf-8")
    lock = (repo_root / "requirements-infra.lock.txt").read_text(encoding="utf-8")
    for line in req.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        assert "==" in stripped, f"Dependência sem versão fixada (==): {stripped}"
    assert "optuna==" in lock
    assert "mlflow-skinny==" in lock
