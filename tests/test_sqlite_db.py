"""Testes de integridade, migrações SQL e provisão dos 3 bancos SQLite."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from industrial_vision.db import (
    DB_NAMES,
    apply_migrations,
    current_schema_version,
    integrity_check,
    provision_databases,
)


def test_provision_three_independent_databases(infra_paths: dict[str, Path]) -> None:
    res = provision_databases(
        infra_paths["local_db_dir"],
        infra_paths["sql_dir"],
        infra_paths["backup_dir"],
    )
    assert set(res.keys()) == set(DB_NAMES)
    for name in DB_NAMES:
        db_file = infra_paths["local_db_dir"] / f"{name}.db"
        assert db_file.exists()
        ok, detail = integrity_check(db_file)
        assert ok is True
        assert detail == "ok"
        assert res[name]["schema_version"] >= 1


def test_migrations_are_idempotent_and_detect_checksum_tampering(tmp_path: Path) -> None:
    mig_dir = tmp_path / "migrations"
    mig_dir.mkdir()
    sql_file = mig_dir / "001_init.sql"
    sql_file.write_text("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT);", encoding="utf-8")
    db_file = tmp_path / "test.db"

    first = apply_migrations(db_file, mig_dir)
    assert first["newly_applied"] == ["001_init.sql"]
    assert current_schema_version(db_file) == 1

    second = apply_migrations(db_file, mig_dir)
    assert second["newly_applied"] == []
    assert current_schema_version(db_file) == 1

    # Alterar migração já aplicada deve falhar explicitamente
    sql_file.write_text("CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT);", encoding="utf-8")
    with pytest.raises(ValueError, match="Checksum divergente"):
        apply_migrations(db_file, mig_dir)


def test_corrupted_sqlite_detected(tmp_path: Path) -> None:
    bad_db = tmp_path / "corrupt.db"
    bad_db.write_bytes(b"not a valid sqlite database file" * 10)
    ok, detail = integrity_check(bad_db)
    assert ok is False
    assert "error" in detail or "not a database" in detail.lower()


def test_row_count_handles_quoted_and_sql_like_table_names(tmp_path: Path) -> None:
    from industrial_vision.db import _db_row_count_total

    db_path = tmp_path / "quoted.db"
    names = ['normal', 'with " quote', 'x"; DROP TABLE normal; --']
    with sqlite3.connect(db_path) as conn:
        for index, name in enumerate(names):
            quoted = '"' + name.replace('"', '""') + '"'
            conn.execute("CREATE TABLE " + quoted + " (value INTEGER)")
            conn.executemany("INSERT INTO " + quoted + " VALUES (?)", [(i,) for i in range(index + 1)])
    assert _db_row_count_total(db_path) == 6
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM normal").fetchone()[0] == 1


def test_row_count_empty_database(tmp_path: Path) -> None:
    from industrial_vision.db import _db_row_count_total

    db_path = tmp_path / "empty.db"
    sqlite3.connect(db_path).close()
    assert _db_row_count_total(db_path) == 0
