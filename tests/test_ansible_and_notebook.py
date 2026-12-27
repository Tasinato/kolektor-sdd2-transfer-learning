"""Testes de idempotência do Ansible e validação estática do notebook."""

from __future__ import annotations

import ast
import os
import shutil
import subprocess
from pathlib import Path

import nbformat
import pytest


def test_ansible_site_playbook_idempotency(repo_root: Path, tmp_path: Path) -> None:
    ansible_bin = shutil.which("ansible-playbook")
    if not ansible_bin:
        pytest.skip("ansible-playbook não disponível neste ambiente")

    drive_root = tmp_path / "MachineLearning"
    local_db_dir = tmp_path / "local_db"
    local_cache_dir = tmp_path / "local_cache"

    env = os.environ.copy()
    env["IV_DRIVE_ROOT"] = str(drive_root)
    env["IV_LOCAL_DB_DIR"] = str(local_db_dir)
    env["IV_LOCAL_CACHE_DIR"] = str(local_cache_dir)

    cmd = [
        ansible_bin,
        "-i", str(repo_root / "ansible" / "inventories" / "ci.yml"),
        str(repo_root / "ansible" / "playbooks" / "site.yml"),
    ]
    run1 = subprocess.run(cmd, cwd=repo_root / "ansible", env=env, capture_output=True, text=True, check=False)
    assert run1.returncode == 0, f"1ª execução falhou:\n{run1.stdout}\n{run1.stderr}"

    run2 = subprocess.run(cmd, cwd=repo_root / "ansible", env=env, capture_output=True, text=True, check=False)
    assert run2.returncode == 0, f"2ª execução falhou:\n{run2.stdout}\n{run2.stderr}"
    assert "changed=0" in run2.stdout, f"Ansible não foi idempotente na 2ª execução:\n{run2.stdout}"


def test_notebooks_valid_schema_and_syntax(repo_root: Path) -> None:
    notebooks = sorted(repo_root.glob("*.ipynb"))
    assert len(notebooks) >= 1
    for nb_path in notebooks:
        nb = nbformat.read(nb_path, as_version=4)
        nbformat.validate(nb)
        for idx, cell in enumerate(nb.cells):
            if cell.cell_type == "code":
                cleaned = "\n".join(
                    line for line in cell.source.splitlines()
                    if not line.lstrip().startswith(("!", "%"))
                )
                ast.parse(cleaned, filename=f"{nb_path.name}:cell_{idx}")
