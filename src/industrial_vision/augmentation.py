"""Data Augmentation configurável (Online padrão e Offline auditável).

Garantias de engenharia e estatística:
- Controles independentes para `use_class_weights`, `use_oversampling` e `augmentation_enabled`.
- Modo `online` é o padrão (zero duplicação desnecessária no Google Drive).
- Modo `offline` persiste imagens derivadas com registro completo de proveniência no SQLite.
- Augmentation e oversampling são proibidos fora do conjunto de treinamento.
- Validação automática contra Data Leakage entre treino, validação e teste.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set

from PIL import Image, ImageEnhance, ImageOps

from .db import connect_sqlite, sha256_file, utc_now_iso


@dataclass(frozen=True)
class AugmentationConfig:
    mode: str = "online"  # 'online' | 'offline'
    augmentation_enabled: bool = True
    use_oversampling: bool = False
    use_class_weights: bool = True
    seed: int = 42
    transforms: Sequence[str] = field(
        default_factory=lambda: ("flip_horizontal", "rotate_90", "brightness")
    )

    def __post_init__(self) -> None:
        if self.mode not in ("online", "offline"):
            raise ValueError(f"Modo inválido: {self.mode}. Use 'online' ou 'offline'.")


@dataclass(frozen=True)
class AugmentationRecord:
    original_file_id: int
    derived_identifier: str
    class_name: str
    transformation: str
    parameters_json: str
    seed: int
    fold_index: Optional[int]
    dataset_version: str
    sha256: str
    relative_path: str


def apply_transform_deterministic(
    image: Image.Image,
    transformation: str,
    seed: int,
) -> tuple[Image.Image, Dict[str, object]]:
    """Aplica uma transformação determinística controlada por seed."""
    rng = random.Random(seed)
    if transformation == "flip_horizontal":
        return ImageOps.mirror(image), {"op": "mirror_horizontal"}
    if transformation == "flip_vertical":
        return ImageOps.flip(image), {"op": "flip_vertical"}
    if transformation == "rotate_90":
        angle = rng.choice([90, 180, 270])
        return image.rotate(angle, expand=False), {"angle": angle}
    if transformation == "brightness":
        factor = round(rng.uniform(0.85, 1.15), 4)
        return ImageEnhance.Brightness(image).enhance(factor), {"factor": factor}
    if transformation == "contrast":
        factor = round(rng.uniform(0.85, 1.15), 4)
        return ImageEnhance.Contrast(image).enhance(factor), {"factor": factor}
    raise ValueError(f"Transformação não suportada: {transformation}")


def validate_no_leakage(
    train_ids: Iterable[int],
    val_ids: Iterable[int],
    test_ids: Optional[Iterable[int]] = None,
    derived_original_ids: Optional[Iterable[int]] = None,
) -> None:
    """Falha explicitamente se houver sobreposição entre splits ou derivados fora do treino."""
    s_train: Set[int] = set(train_ids)
    s_val: Set[int] = set(val_ids)
    s_test: Set[int] = set(test_ids or [])

    if s_train & s_val:
        raise ValueError(f"Data leakage detectado entre treino e validação: {s_train & s_val}")
    if s_train & s_test:
        raise ValueError(f"Data leakage detectado entre treino e teste: {s_train & s_test}")
    if s_val & s_test:
        raise ValueError(f"Data leakage detectado entre validação e teste: {s_val & s_test}")

    if derived_original_ids is not None:
        s_derived = set(derived_original_ids)
        leak_val = s_derived & s_val
        leak_test = s_derived & s_test
        if leak_val or leak_test:
            raise ValueError(
                "Data leakage detectado: imagens derivadas originadas de validação/teste "
                f"(val={leak_val}, test={leak_test})."
            )
        outside_train = s_derived - s_train
        if outside_train:
            raise ValueError(
                f"Imagens derivadas referenciam IDs fora do treino: {outside_train}"
            )


def apply_offline_augmentation(
    db_path: Path,
    drive_root: Path,
    dataset_relative_root: str,
    dataset_version: str,
    train_file_ids: Sequence[int],
    val_file_ids: Sequence[int],
    test_file_ids: Sequence[int],
    config: AugmentationConfig,
    fold_index: Optional[int] = None,
    target_role: str = "train",
) -> List[AugmentationRecord]:
    """Gera imagens aumentadas em disco (somente treino) e registra proveniência no SQLite."""
    if target_role != "train":
        raise ValueError("Data Augmentation é permitido exclusivamente no conjunto de treinamento.")
    if not config.augmentation_enabled:
        return []
    if config.mode != "offline":
        raise ValueError("apply_offline_augmentation exige config.mode == 'offline'.")

    validate_no_leakage(train_file_ids, val_file_ids, test_file_ids)

    aug_dir = drive_root / dataset_relative_root / "augmented" / dataset_version
    if fold_index is not None:
        aug_dir = aug_dir / f"fold_{fold_index}"
    aug_dir.mkdir(parents=True, exist_ok=True)

    records: List[AugmentationRecord] = []
    conn = connect_sqlite(db_path)
    try:
        for file_id in train_file_ids:
            row = conn.execute(
                "SELECT file_id, relative_path, class_name FROM dataset_files WHERE file_id = ?;",
                (file_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"file_id não encontrado no catálogo: {file_id}")

            src_path = drive_root / dataset_relative_root / row["relative_path"]
            with Image.open(src_path) as img:
                rgb = img.convert("RGB")
                for t_idx, transform_name in enumerate(config.transforms):
                    derived_seed = config.seed + (file_id * 1009) + t_idx
                    out_img, params = apply_transform_deterministic(rgb, transform_name, derived_seed)
                    fold_tag = f"f{fold_index}" if fold_index is not None else "holdout"
                    derived_id = (
                        f"{dataset_version}_{fold_tag}_id{file_id}_{transform_name}_s{derived_seed}"
                    )
                    filename = f"{derived_id}.png"
                    out_path = aug_dir / filename
                    out_img.save(out_path, format="PNG")
                    digest = sha256_file(out_path)
                    rel_path = out_path.relative_to(drive_root / dataset_relative_root).as_posix()
                    params_json = json.dumps(params, sort_keys=True)

                    conn.execute(
                        """
                        INSERT OR REPLACE INTO augmented_artifacts (
                            original_file_id, derived_identifier, class_name,
                            transformation, parameters_json, seed, fold_index,
                            dataset_version, sha256, relative_path, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            file_id,
                            derived_id,
                            row["class_name"],
                            transform_name,
                            params_json,
                            derived_seed,
                            fold_index,
                            dataset_version,
                            digest,
                            rel_path,
                            utc_now_iso(),
                        ),
                    )
                    records.append(
                        AugmentationRecord(
                            original_file_id=file_id,
                            derived_identifier=derived_id,
                            class_name=row["class_name"],
                            transformation=transform_name,
                            parameters_json=params_json,
                            seed=derived_seed,
                            fold_index=fold_index,
                            dataset_version=dataset_version,
                            sha256=digest,
                            relative_path=rel_path,
                        )
                    )
        conn.commit()
    finally:
        conn.close()

    return records
