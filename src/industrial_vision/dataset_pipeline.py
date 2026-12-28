"""Pipeline de gerenciamento de datasets (10 etapas rastreáveis).

Fluxo implementado:
1. Consultar o catálogo de datasets no SQLite.
2. Verificar a existência do dataset no Google Drive.
3. Validar versão e integridade (SHA-256).
4. Baixar da fonte oficial somente quando necessário (opcional via callback).
5. Preservar os arquivos originais em `raw/`.
6. Registrar metadados no SQLite (sem armazenar imagens como BLOB).
7. Transferir/sincronizar para o cache local da VM do Colab.
8. Preparar divisões estratificadas de treino, validação e teste.
9. Aplicar transformações autorizadas (apenas treino).
10. Registrar artefatos e eventos de proveniência.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from PIL import Image

from .db import connect_sqlite, sha256_file, utc_now_iso


def log_provenance(
    db_path: Path,
    dataset_id: Optional[int],
    step_name: str,
    status: str,
    details: Optional[Dict[str, object]] = None,
) -> None:
    conn = connect_sqlite(db_path)
    try:
        conn.execute(
            """
            INSERT INTO provenance_events (dataset_id, step_name, status, details_json, created_at)
            VALUES (?, ?, ?, ?, ?);
            """,
            (
                dataset_id,
                step_name,
                status,
                json.dumps(details or {}, ensure_ascii=False, sort_keys=True),
                utc_now_iso(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def register_dataset(
    db_path: Path,
    name: str,
    version: str,
    relative_root: str,
    classes: Sequence[Tuple[str, int]],
    source_url: Optional[str] = None,
    license_name: Optional[str] = None,
    description: Optional[str] = None,
) -> int:
    """Registra (ou atualiza) um dataset no catálogo SQLite de forma idempotente."""
    now = utc_now_iso()
    conn = connect_sqlite(db_path)
    try:
        conn.execute(
            """
            INSERT INTO datasets (
                name, version, source_url, license, description,
                relative_root, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'registered', ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                version=excluded.version,
                source_url=excluded.source_url,
                license=excluded.license,
                description=excluded.description,
                relative_root=excluded.relative_root,
                updated_at=excluded.updated_at;
            """,
            (name, version, source_url, license_name, description, relative_root, now, now),
        )
        row = conn.execute("SELECT dataset_id FROM datasets WHERE name = ?;", (name,)).fetchone()
        dataset_id = int(row["dataset_id"])

        for class_name, label_idx in classes:
            conn.execute(
                """
                INSERT OR IGNORE INTO classes (dataset_id, name, label_index)
                VALUES (?, ?, ?);
                """,
                (dataset_id, class_name, label_idx),
            )
        conn.commit()
    finally:
        conn.close()

    log_provenance(db_path, dataset_id, "catalog_register", "ok", {"name": name, "version": version})
    return dataset_id


def scan_and_register_files(
    db_path: Path,
    dataset_id: int,
    dataset_dir: Path,
    image_files: Sequence[Tuple[Path, str, str, Optional[Path]]],
) -> Dict[str, int]:
    """Registra arquivos de imagem (caminho relativo + SHA-256 + dimensões) sem BLOBs.

    Cada item de `image_files` é `(img_path, class_name, split_origin, mask_path_or_none)`.
    """
    seen_hashes: Dict[str, str] = {}
    registered = 0
    duplicates = 0
    conn = connect_sqlite(db_path)
    try:
        for img_path, class_name, split_origin, mask_path in image_files:
            rel_path = img_path.relative_to(dataset_dir).as_posix()
            mask_rel = mask_path.relative_to(dataset_dir).as_posix() if mask_path else None
            digest = sha256_file(img_path)
            size_bytes = img_path.stat().st_size
            with Image.open(img_path) as im:
                width, height = im.size

            is_dup = 1 if digest in seen_hashes else 0
            reason = f"duplicate_of:{seen_hashes[digest]}" if is_dup else None
            if not is_dup:
                seen_hashes[digest] = rel_path
            else:
                duplicates += 1

            conn.execute(
                """
                INSERT INTO dataset_files (
                    dataset_id, relative_path, mask_relative_path, class_name,
                    split_origin, sha256, size_bytes, width, height,
                    is_duplicate, is_excluded, exclusion_reason, registered_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(dataset_id, relative_path) DO UPDATE SET
                    sha256=excluded.sha256,
                    size_bytes=excluded.size_bytes,
                    width=excluded.width,
                    height=excluded.height,
                    is_duplicate=excluded.is_duplicate,
                    is_excluded=excluded.is_excluded,
                    exclusion_reason=excluded.exclusion_reason;
                """,
                (
                    dataset_id,
                    rel_path,
                    mask_rel,
                    class_name,
                    split_origin,
                    digest,
                    size_bytes,
                    width,
                    height,
                    is_dup,
                    is_dup,
                    reason,
                    utc_now_iso(),
                ),
            )
            registered += 1
        conn.commit()
    finally:
        conn.close()

    summary = {"registered": registered, "duplicates": duplicates}
    log_provenance(db_path, dataset_id, "register_metadata", "ok", summary)
    return summary


def verify_dataset_integrity(
    db_path: Path,
    dataset_id: int,
    dataset_dir: Path,
) -> Dict[str, object]:
    """Confere se todos os arquivos catalogados existem e mantêm o SHA-256 registrado."""
    conn = connect_sqlite(db_path)
    try:
        rows = conn.execute(
            "SELECT relative_path, sha256 FROM dataset_files WHERE dataset_id = ?;",
            (dataset_id,),
        ).fetchall()
    finally:
        conn.close()

    missing: List[str] = []
    mismatched: List[str] = []
    for row in rows:
        target = dataset_dir / row["relative_path"]
        if not target.exists():
            missing.append(row["relative_path"])
        elif sha256_file(target) != row["sha256"]:
            mismatched.append(row["relative_path"])

    ok = len(missing) == 0 and len(mismatched) == 0
    result: Dict[str, object] = {
        "ok": ok,
        "checked": len(rows),
        "missing": missing,
        "mismatched": mismatched,
    }
    log_provenance(
        db_path,
        dataset_id,
        "verify_integrity",
        "ok" if ok else "failed",
        {"checked": len(rows), "missing": len(missing), "mismatched": len(mismatched)},
    )
    return result


def sync_to_local_cache(
    dataset_dir: Path,
    cache_dir: Path,
    relative_files: Sequence[str],
) -> int:
    """Copia apenas os arquivos necessários do Drive para o SSD temporário da VM."""
    copied = 0
    for rel in relative_files:
        src = dataset_dir / rel
        dst = cache_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
            copied += 1
    return copied


def save_split_assignments(
    db_path: Path,
    dataset_id: int,
    split_name: str,
    seed: int,
    assignments: Sequence[Tuple[int, str, Optional[int]]],
) -> int:
    """Grava atribuições (file_id, role, fold_index) na tabela `splits`."""
    now = utc_now_iso()
    conn = connect_sqlite(db_path)
    try:
        for file_id, role, fold_index in assignments:
            conn.execute(
                """
                INSERT OR REPLACE INTO splits (
                    dataset_id, split_name, fold_index, seed, file_id, role, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (dataset_id, split_name, fold_index, seed, file_id, role, now),
            )
        conn.commit()
    finally:
        conn.close()
    log_provenance(
        db_path,
        dataset_id,
        "save_splits",
        "ok",
        {"split_name": split_name, "seed": seed, "count": len(assignments)},
    )
    return len(assignments)


def ensure_dataset_present(
    db_path: Path,
    dataset_id: int,
    target_archive: Path,
    downloader: Optional[Callable[[Path], None]] = None,
) -> bool:
    """Baixa da fonte oficial somente quando o arquivo não existe localmente/no Drive."""
    if target_archive.exists() and target_archive.stat().st_size > 0:
        log_provenance(db_path, dataset_id, "ensure_present", "skipped", {"reason": "already_exists"})
        return False
    if downloader is None:
        log_provenance(db_path, dataset_id, "ensure_present", "failed", {"reason": "no_downloader"})
        raise FileNotFoundError(f"Arquivo ausente e sem downloader configurado: {target_archive}")
    target_archive.parent.mkdir(parents=True, exist_ok=True)
    downloader(target_archive)
    log_provenance(db_path, dataset_id, "ensure_present", "ok", {"archive": target_archive.name})
    return True
