"""Exercita o papel com instalação habilitada usando um pacote já instalado."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest


def test_python_deps_enabled_is_idempotent(repo_root: Path, tmp_path: Path) -> None:
    ansible = shutil.which("ansible-playbook")
    if not ansible:
        pytest.skip("ansible-playbook não disponível")

    play = tmp_path / "python-deps.yml"
    role = repo_root / "ansible" / "roles" / "python_deps"
    play.write_text(
        "---\n"
        "- hosts: all\n"
        "  connection: local\n"
        "  gather_facts: false\n"
        "  vars:\n"
        "    ansible_python_interpreter: '{{ ansible_playbook_python }}'\n"
        "    install_python_deps: true\n"
        "    infra_python_packages: [pip]\n"
        f"  roles: ['{role}']\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["ANSIBLE_NOCOLOR"] = "1"
    env["PIP_NO_INDEX"] = "1"
    for attempt in range(2):
        result = subprocess.run(
            [ansible, "-i", "localhost,", str(play)],
            env=env, capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, result.stdout + "\n" + result.stderr
        if attempt == 1:
            assert "changed=0" in result.stdout, result.stdout
