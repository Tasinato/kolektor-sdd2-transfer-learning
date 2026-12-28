"""Configuração parametrizada por variáveis de ambiente (sem caminhos pessoais)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


REQUIRED_DRIVE_SUBDIRS: List[str] = [
    "datasets/kolektor_sdd2/raw",
    "datasets/kolektor_sdd2/interim",
    "datasets/kolektor_sdd2/processed",
    "datasets/kolektor_sdd2/augmented",
    "datasets/kolektor_sdd2/manifests",
    "datasets/kolektor_sdd2/splits",
    "datasets/kolektor_sdd2/metadata",
    "datasets/cats_vs_dogs",
    "databases",
    "experiments",
    "models",
    "checkpoints",
    "reports",
    "backups",
    "logs",
]


@dataclass(frozen=True)
class InfraConfig:
    """Caminhos e parâmetros operacionais da infraestrutura Cloud-First."""

    drive_root: Path
    local_db_dir: Path
    local_cache_dir: Path
    sql_dir: Path
    db_backup_dir: Path = field(init=False)
    retention_backups: int = 10
    lock_timeout_seconds: float = 15.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "db_backup_dir", self.drive_root / "databases")

    def required_drive_dirs(self) -> List[Path]:
        return [self.drive_root / rel for rel in REQUIRED_DRIVE_SUBDIRS]


def default_config() -> InfraConfig:
    """Constrói a configuração a partir de variáveis de ambiente com defaults do Colab."""
    repo_root = Path(os.environ.get("IV_REPO_ROOT", Path(__file__).resolve().parents[2]))
    drive_root = Path(
        os.environ.get("IV_DRIVE_ROOT", "/content/drive/MyDrive/MachineLearning")
    )
    local_db_dir = Path(os.environ.get("IV_LOCAL_DB_DIR", "/content/databases"))
    local_cache_dir = Path(os.environ.get("IV_LOCAL_CACHE_DIR", "/content/data_cache"))
    sql_dir = Path(os.environ.get("IV_SQL_DIR", repo_root / "sql"))
    retention = int(os.environ.get("IV_BACKUP_RETENTION", "10"))
    return InfraConfig(
        drive_root=drive_root,
        local_db_dir=local_db_dir,
        local_cache_dir=local_cache_dir,
        sql_dir=sql_dir,
        retention_backups=retention,
    )
