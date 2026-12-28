"""Fixtures sintéticas e isoladas (sem acesso ao Google Drive pessoal)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def infra_paths(tmp_path: Path) -> dict[str, Path]:
    drive_root = tmp_path / "MachineLearning"
    local_db_dir = tmp_path / "local_databases"
    local_cache_dir = tmp_path / "local_cache"
    return {
        "drive_root": drive_root,
        "local_db_dir": local_db_dir,
        "local_cache_dir": local_cache_dir,
        "backup_dir": drive_root / "databases",
        "sql_dir": REPO_ROOT / "sql",
    }


@pytest.fixture
def synthetic_dataset(infra_paths: dict[str, Path]) -> tuple[Path, list[tuple[Path, str, str, Path | None]]]:
    ds_dir = infra_paths["drive_root"] / "datasets" / "kolektor_sdd2"
    raw_train = ds_dir / "raw" / "train"
    raw_test = ds_dir / "raw" / "test"
    raw_train.mkdir(parents=True, exist_ok=True)
    raw_test.mkdir(parents=True, exist_ok=True)

    records: list[tuple[Path, str, str, Path | None]] = []
    # 6 imagens sintéticas distintas (4 treino, 2 teste)
    colors = [
        (10, 20, 30),
        (40, 50, 60),
        (70, 80, 90),
        (100, 110, 120),
        (130, 140, 150),
        (160, 170, 180),
    ]
    for i, rgb in enumerate(colors):
        split_origin = "train" if i < 4 else "test"
        target_dir = raw_train if i < 4 else raw_test
        class_name = "com_defeito" if i % 2 == 1 else "sem_defeito"
        img_path = target_dir / f"img_{i:02d}.png"
        Image.new("RGB", (32, 32), color=rgb).save(img_path, format="PNG")
        records.append((img_path, class_name, split_origin, None))
    return ds_dir, records


@pytest.fixture(autouse=True)
def forbid_imagemath_during_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Detect ImageMath evaluation in exercised test paths, including indirect calls."""
    from PIL import ImageMath

    def blocked(*args: object, **kwargs: object) -> None:
        pytest.fail("ImageMath evaluation requires review of GHSA-rr9w-vmjp-9cg9")

    for name in ("eval", "unsafe_eval", "lambda_eval"):
        if hasattr(ImageMath, name):
            monkeypatch.setattr(ImageMath, name, blocked)
