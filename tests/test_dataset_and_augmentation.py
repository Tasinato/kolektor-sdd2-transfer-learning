"""Testes do pipeline de datasets, cache local, ausência de BLOBs e anti-leakage."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from industrial_vision.augmentation import (
    AugmentationConfig,
    apply_offline_augmentation,
    apply_transform_deterministic,
    validate_no_leakage,
)
from industrial_vision.dataset_pipeline import (
    ensure_dataset_present,
    register_dataset,
    scan_and_register_files,
    sync_to_local_cache,
    verify_dataset_integrity,
)
from industrial_vision.db import apply_migrations, connect_sqlite


def test_dataset_pipeline_and_no_blob_storage(
    infra_paths: dict[str, Path],
    synthetic_dataset: tuple[Path, list[tuple[Path, str, str, Path | None]]],
) -> None:
    ds_dir, records = synthetic_dataset
    db = infra_paths["local_db_dir"] / "datasets.db"
    apply_migrations(db, infra_paths["sql_dir"] / "datasets")

    dataset_id = register_dataset(
        db,
        name="kolektor_sdd2",
        version="1.0.0",
        relative_root="datasets/kolektor_sdd2",
        classes=[("sem_defeito", 0), ("com_defeito", 1)],
    )
    summary = scan_and_register_files(db, dataset_id, ds_dir, records)
    assert summary["registered"] == 6
    assert summary["duplicates"] == 0

    # Verifica que não há colunas BLOB na tabela dataset_files
    conn = connect_sqlite(db)
    cols = conn.execute("PRAGMA table_info(dataset_files);").fetchall()
    conn.close()
    assert all("BLOB" not in (c["type"] or "").upper() for c in cols)

    check = verify_dataset_integrity(db, dataset_id, ds_dir)
    assert check["ok"] is True
    assert check["checked"] == 6

    # Sync para cache local da VM
    rels = [p.relative_to(ds_dir).as_posix() for p, _, _, _ in records[:2]]
    copied = sync_to_local_cache(ds_dir, infra_paths["local_cache_dir"], rels)
    assert copied == 2
    copied_again = sync_to_local_cache(ds_dir, infra_paths["local_cache_dir"], rels)
    assert copied_again == 0

    # ensure_dataset_present não baixa quando já existe
    archive = ds_dir / "raw" / "mock.zip"
    archive.write_bytes(b"zipdata")
    called = []
    downloaded = ensure_dataset_present(db, dataset_id, archive, downloader=lambda p: called.append(p))
    assert downloaded is False
    assert called == []


def test_offline_augmentation_reproducible_and_leakage_blocked(
    infra_paths: dict[str, Path],
    synthetic_dataset: tuple[Path, list[tuple[Path, str, str, Path | None]]],
) -> None:
    ds_dir, records = synthetic_dataset
    db = infra_paths["local_db_dir"] / "datasets.db"
    apply_migrations(db, infra_paths["sql_dir"] / "datasets")
    dataset_id = register_dataset(
        db,
        name="kolektor_sdd2",
        version="1.0.0",
        relative_root="datasets/kolektor_sdd2",
        classes=[("sem_defeito", 0), ("com_defeito", 1)],
    )
    scan_and_register_files(db, dataset_id, ds_dir, records)

    conn = connect_sqlite(db)
    rows = conn.execute("SELECT file_id, split_origin FROM dataset_files ORDER BY file_id;").fetchall()
    conn.close()
    train_ids = [int(r["file_id"]) for r in rows if r["split_origin"] == "train"]
    test_ids = [int(r["file_id"]) for r in rows if r["split_origin"] == "test"]
    val_ids = [train_ids.pop()]

    cfg = AugmentationConfig(mode="offline", seed=42, transforms=("flip_horizontal", "brightness"))

    # Bloqueio explícito fora do treino
    with pytest.raises(ValueError, match="exclusivamente no conjunto de treinamento"):
        apply_offline_augmentation(
            db, infra_paths["drive_root"], "datasets/kolektor_sdd2", "1.0.0",
            train_ids, val_ids, test_ids, cfg, fold_index=0, target_role="val",
        )

    # Execução válida apenas no treino
    aug_records = apply_offline_augmentation(
        db, infra_paths["drive_root"], "datasets/kolektor_sdd2", "1.0.0",
        train_ids, val_ids, test_ids, cfg, fold_index=0, target_role="train",
    )
    assert len(aug_records) == len(train_ids) * 2
    validate_no_leakage(
        train_ids,
        val_ids,
        test_ids,
        derived_original_ids=[r.original_file_id for r in aug_records],
    )

    # Verifica falha quando derivado referencia validação
    with pytest.raises(ValueError, match="Data leakage"):
        validate_no_leakage(train_ids, val_ids, test_ids, derived_original_ids=val_ids)

    # Reprodutibilidade determinística
    sample = Image.new("RGB", (16, 16), color=(100, 150, 200))
    img1, p1 = apply_transform_deterministic(sample, "brightness", seed=123)
    img2, p2 = apply_transform_deterministic(sample, "brightness", seed=123)
    assert p1 == p2
    assert list(img1.getdata()) == list(img2.getdata())
