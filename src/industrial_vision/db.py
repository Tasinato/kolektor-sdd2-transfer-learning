"""Gerenciamento robusto de bancos SQLite (VM ativa + backups no Drive).

Regras fundamentais:
- Google Drive nunca hospeda um banco SQLite ativo.
- Bancos operam em `/content/databases/` (ou `local_db_dir` em testes/CI).
- Backups consistentes usam exclusivamente a SQLite Backup API + SHA-256.
- `PRAGMA integrity_check` é obrigatório antes de backup e após restauração.
- Backups válidos nunca são sobrescritos por bancos vazios ou corrompidos.
- Controle de concorrência via `fcntl.flock` e substituição atômica.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

DB_NAMES: Tuple[str, ...] = ("datasets", "optuna", "mlflow")
BACKUP_MANIFEST_NAME = "backup_manifest.json"
_MIGRATION_RE = re.compile(r"^(\d+)_(.+)\.sql$")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


@contextlib.contextmanager
def file_lock(lock_path: Path, timeout: float = 15.0) -> Iterator[None]:
    """Lock exclusivo não-bloqueante com retry e timeout para evitar corrida."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    deadline = time.monotonic() + timeout
    try:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Timeout ao adquirir lock: {lock_path}")
                time.sleep(0.05)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def connect_sqlite(db_path: Path, timeout: float = 30.0) -> sqlite3.Connection:
    """Abre conexão SQLite com WAL, foreign keys e busy_timeout."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=timeout)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    return conn


def integrity_check(db_path: Path) -> Tuple[bool, str]:
    """Executa PRAGMA integrity_check e valida se o arquivo é um SQLite legível."""
    if not db_path.exists() or db_path.stat().st_size == 0:
        return False, "arquivo inexistente ou vazio"
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=10.0)
        try:
            row = conn.execute("PRAGMA integrity_check;").fetchone()
            status = row[0] if row else "empty_result"
            return (status == "ok"), status
        finally:
            conn.close()
    except sqlite3.DatabaseError as exc:
        return False, f"database_error: {exc}"


def _list_user_tables(db_path: Path) -> List[str]:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=10.0)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        ).fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def _db_row_count_total(db_path: Path) -> int:
    tables = _list_user_tables(db_path)
    if not tables:
        return 0
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=10.0)
    try:
        total = 0
        for table in tables:
            # SQLite placeholders bind values, not identifiers. Quote each schema name.
            if "\x00" in table:
                raise ValueError("Invalid SQLite table name")
            quoted_table = '"' + table.replace('"', '""') + '"'
            total += int(conn.execute(f"SELECT COUNT(*) FROM {quoted_table};").fetchone()[0])  # nosec B608 - escaped SQLite identifier
        return total
    finally:
        conn.close()


def _discover_migrations(migrations_dir: Path) -> List[Tuple[int, str, Path]]:
    found: List[Tuple[int, str, Path]] = []
    if not migrations_dir.exists():
        return found
    for path in sorted(migrations_dir.glob("*.sql")):
        match = _MIGRATION_RE.match(path.name)
        if match:
            found.append((int(match.group(1)), match.group(2), path))
    found.sort(key=lambda item: item[0])
    return found


def apply_migrations(db_path: Path, migrations_dir: Path) -> Dict[str, object]:
    """Aplica migrações SQL versionadas de forma idempotente e auditável."""
    lock_path = db_path.with_suffix(db_path.suffix + ".lock")
    with file_lock(lock_path):
        conn = connect_sqlite(db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    checksum_sha256 TEXT NOT NULL,
                    applied_at TEXT NOT NULL
                );
                """
            )
            applied_rows = conn.execute(
                "SELECT version, checksum_sha256 FROM schema_migrations;"
            ).fetchall()
            applied = {int(r["version"]): r["checksum_sha256"] for r in applied_rows}

            newly_applied: List[str] = []
            for version, name, sql_path in _discover_migrations(migrations_dir):
                sql_text = sql_path.read_text(encoding="utf-8")
                checksum = hashlib.sha256(sql_text.encode("utf-8")).hexdigest()
                if version in applied:
                    if applied[version] != checksum:
                        raise ValueError(
                            f"Checksum divergente para migração já aplicada {sql_path.name}"
                        )
                    continue
                conn.executescript(sql_text)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO schema_migrations
                        (version, name, checksum_sha256, applied_at)
                    VALUES (?, ?, ?, ?);
                    """,
                    (version, name, checksum, utc_now_iso()),
                )
                conn.commit()
                newly_applied.append(sql_path.name)

            current_version = max(
                [int(r["version"]) for r in conn.execute("SELECT version FROM schema_migrations;").fetchall()],
                default=0,
            )
        finally:
            conn.close()

    ok, detail = integrity_check(db_path)
    if not ok:
        raise RuntimeError(f"Integridade falhou após migrações em {db_path}: {detail}")
    return {
        "db_path": str(db_path),
        "schema_version": current_version,
        "newly_applied": newly_applied,
        "integrity": detail,
    }


def current_schema_version(db_path: Path) -> int:
    if not db_path.exists():
        return 0
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=10.0)
    try:
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        }
        if "schema_migrations" not in tables:
            return 0
        row = conn.execute("SELECT MAX(version) FROM schema_migrations;").fetchone()
        return int(row[0] or 0)
    finally:
        conn.close()


def _load_manifest(manifest_path: Path) -> Dict[str, object]:
    if not manifest_path.exists():
        return {"databases": {}}
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"databases": {}}


def _save_manifest_atomic(manifest_path: Path, data: Dict[str, object]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(manifest_path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=True)
        os.replace(tmp_name, manifest_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def backup_database(
    db_name: str,
    local_db_path: Path,
    backup_dir: Path,
    retention: int = 10,
    allow_empty_override: bool = False,
) -> Dict[str, object]:
    """Cria backup consistente via SQLite Backup API com versão, data e SHA-256."""
    ok, detail = integrity_check(local_db_path)
    if not ok:
        raise ValueError(
            f"Backup abortado: banco local inválido ou corrompido ({detail}): {local_db_path}"
        )

    user_tables = _list_user_tables(local_db_path)
    if not user_tables:
        raise ValueError(f"Backup abortado: banco sem tabelas de usuário: {local_db_path}")

    backup_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = backup_dir / BACKUP_MANIFEST_NAME
    lock_path = backup_dir / f".{db_name}.backup.lock"

    with file_lock(lock_path):
        manifest = _load_manifest(manifest_path)
        db_entries: Dict[str, List[Dict[str, object]]] = manifest.setdefault("databases", {})  # type: ignore[assignment]
        history = db_entries.get(db_name, [])

        local_rows = _db_row_count_total(local_db_path)
        if history and not allow_empty_override and local_rows == 0:
            latest_prev = history[-1]
            prev_rows = int(latest_prev.get("row_count", 0))  # type: ignore[arg-type]
            if prev_rows > 0:
                raise ValueError(
                    f"Backup abortado para proteger histórico: banco local '{db_name}' "
                    f"está vazio (0 linhas) e backup anterior possui {prev_rows} linhas."
                )

        schema_version = current_schema_version(local_db_path)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        target_name = f"{db_name}_v{schema_version:03d}_{timestamp}.db"
        target_path = backup_dir / target_name
        latest_path = backup_dir / f"{db_name}.db"

        fd, tmp_name = tempfile.mkstemp(dir=str(backup_dir), suffix=".db.part")
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            src_conn = sqlite3.connect(str(local_db_path), timeout=30.0)
            dst_conn = sqlite3.connect(str(tmp_path), timeout=30.0)
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()

            bkp_ok, bkp_detail = integrity_check(tmp_path)
            if not bkp_ok:
                raise RuntimeError(f"Backup gerado falhou integrity_check: {bkp_detail}")

            checksum = sha256_file(tmp_path)
            size_bytes = tmp_path.stat().st_size

            # Evita sobrescrever arquivo no mesmo segundo
            counter = 1
            while target_path.exists():
                target_name = f"{db_name}_v{schema_version:03d}_{timestamp}_{counter:02d}.db"
                target_path = backup_dir / target_name
                counter += 1

            os.replace(tmp_path, target_path)

            # Atualiza ponteiro estável `<db_name>.db` via cópia atômica
            tmp_latest = backup_dir / f".{db_name}.db.latest.part"
            shutil.copy2(target_path, tmp_latest)
            os.replace(tmp_latest, latest_path)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise

        entry: Dict[str, object] = {
            "filename": target_name,
            "sha256": checksum,
            "size_bytes": size_bytes,
            "schema_version": schema_version,
            "row_count": local_rows,
            "created_at": utc_now_iso(),
            "integrity": "ok",
        }
        history.append(entry)

        # Retenção segura: mantém os `retention` mais recentes
        if retention > 0 and len(history) > retention:
            to_prune = history[:-retention]
            history = history[-retention:]
            for old in to_prune:
                old_file = backup_dir / str(old.get("filename", ""))
                if old_file.exists():
                    old_file.unlink()

        db_entries[db_name] = history
        _save_manifest_atomic(manifest_path, manifest)

        # Arquivo lateral de checksum para auditoria direta
        (backup_dir / f"{target_name}.sha256").write_text(
            f"{checksum}  {target_name}\n", encoding="utf-8"
        )
        return entry


def restore_database(
    db_name: str,
    backup_dir: Path,
    local_db_path: Path,
) -> Dict[str, object]:
    """Restaura o backup íntegro mais recente com validação SHA-256 e integrity_check."""
    manifest_path = backup_dir / BACKUP_MANIFEST_NAME
    manifest = _load_manifest(manifest_path)
    history: List[Dict[str, object]] = manifest.get("databases", {}).get(db_name, [])  # type: ignore[union-attr]

    candidates: List[Tuple[Path, Optional[str]]] = []
    for entry in reversed(history):
        fname = str(entry.get("filename", ""))
        expected = str(entry.get("sha256", "")) or None
        candidates.append((backup_dir / fname, expected))

    fallback = backup_dir / f"{db_name}.db"
    if fallback.exists():
        candidates.append((fallback, None))

    local_db_path.parent.mkdir(parents=True, exist_ok=True)
    for src_path, expected_sha in candidates:
        if not src_path.exists():
            continue
        if expected_sha and sha256_file(src_path) != expected_sha:
            continue
        ok, _ = integrity_check(src_path)
        if not ok:
            continue

        fd, tmp_name = tempfile.mkstemp(dir=str(local_db_path.parent), suffix=".restore.tmp")
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            src_conn = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True, timeout=30.0)
            dst_conn = sqlite3.connect(str(tmp_path), timeout=30.0)
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()

            dst_ok, dst_detail = integrity_check(tmp_path)
            if not dst_ok:
                continue
            os.replace(tmp_path, local_db_path)
            return {
                "restored": True,
                "db_name": db_name,
                "source": src_path.name,
                "sha256": sha256_file(local_db_path),
                "integrity": dst_detail,
            }
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

    return {"restored": False, "db_name": db_name, "reason": "no_valid_backup_found"}


def provision_databases(
    local_db_dir: Path,
    sql_dir: Path,
    backup_dir: Optional[Path] = None,
    db_names: Tuple[str, ...] = DB_NAMES,
) -> Dict[str, Dict[str, object]]:
    """Provisiona os 3 bancos SQLite: restaura backup se existir e aplica migrações."""
    local_db_dir.mkdir(parents=True, exist_ok=True)
    results: Dict[str, Dict[str, object]] = {}
    for db_name in db_names:
        db_path = local_db_dir / f"{db_name}.db"
        restored_info: Dict[str, object] = {"restored": False}
        if not db_path.exists() and backup_dir is not None and backup_dir.exists():
            restored_info = restore_database(db_name, backup_dir, db_path)
        mig_info = apply_migrations(db_path, sql_dir / db_name)
        results[db_name] = {
            **mig_info,
            "restored_from_backup": bool(restored_info.get("restored", False)),
            "backup_source": restored_info.get("source"),
        }
    return results
