"""Testes de backup consistente, restauração automática, proteção contra banco vazio e recuperação."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from industrial_vision.db import (
    BACKUP_MANIFEST_NAME,
    apply_migrations,
    backup_database,
    connect_sqlite,
    restore_database,
    sha256_file,
)


def test_backup_restore_and_empty_protection(infra_paths: dict[str, Path]) -> None:
    local_db = infra_paths["local_db_dir"] / "datasets.db"
    backup_dir = infra_paths["backup_dir"]
    apply_migrations(local_db, infra_paths["sql_dir"] / "datasets")

    # Insere um registro real no catálogo
    conn = connect_sqlite(local_db)
    conn.execute(
        """
        INSERT INTO datasets (name, version, relative_root, created_at, updated_at)
        VALUES ('ksdd2', '1.0', 'datasets/kolektor_sdd2', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        """
    )
    conn.commit()
    conn.close()

    entry = backup_database("datasets", local_db, backup_dir)
    assert entry["integrity"] == "ok"
    assert (backup_dir / str(entry["filename"])).exists()
    assert (backup_dir / f"{entry['filename']}.sha256").exists()

    # Tentar sobrescrever backup válido com um banco recém-criado/vazio deve falhar
    empty_db = infra_paths["local_db_dir"] / "datasets_empty.db"
    apply_migrations(empty_db, infra_paths["sql_dir"] / "datasets")
    # Remove apenas a linha de schema_migrations para simular banco completamente vazio
    c2 = connect_sqlite(empty_db)
    c2.execute("DELETE FROM schema_migrations;")
    c2.commit()
    c2.close()
    with pytest.raises(ValueError, match="proteger histórico"):
        backup_database("datasets", empty_db, backup_dir)

    # Simula perda total da VM (sessão 2 do Colab) e restauração automática
    local_db.unlink()
    restored = restore_database("datasets", backup_dir, local_db)
    assert restored["restored"] is True
    assert restored["integrity"] == "ok"
    assert sha256_file(local_db) == restored["sha256"]

    conn_check = connect_sqlite(local_db)
    row = conn_check.execute("SELECT name, version FROM datasets WHERE name='ksdd2';").fetchone()
    conn_check.close()
    assert row is not None
    assert row["version"] == "1.0"


def test_restore_skips_tampered_backup_and_falls_back(infra_paths: dict[str, Path]) -> None:
    local_db = infra_paths["local_db_dir"] / "optuna.db"
    backup_dir = infra_paths["backup_dir"]
    apply_migrations(local_db, infra_paths["sql_dir"] / "optuna")

    first = backup_database("optuna", local_db, backup_dir)
    second = backup_database("optuna", local_db, backup_dir)

    # Corrompe apenas o backup mais recente
    (backup_dir / str(second["filename"])).write_bytes(b"corrupted")

    local_db.unlink()
    restored = restore_database("optuna", backup_dir, local_db)
    assert restored["restored"] is True
    assert restored["source"] == first["filename"]
    assert (backup_dir / BACKUP_MANIFEST_NAME).exists()
    manifest = json.loads((backup_dir / BACKUP_MANIFEST_NAME).read_text(encoding="utf-8"))
    assert len(manifest["databases"]["optuna"]) == 2
