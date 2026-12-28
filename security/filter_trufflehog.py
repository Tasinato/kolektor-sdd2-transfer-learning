"""Filter only the reviewed PNG false positives from a TruffleHog JSONL report."""
import base64
import binascii
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

PNG_SHA256 = "09f9cfdee1b0c21710ba2cc70f5d22d0d63ad6c4a9376327a4a8943b3571478f"
ALLOWED = {
    ("84a505fe22dd4a7554a6051d4f0328b7484fe199", "KolektorSDD2_DIO_Comparativo.ipynb", 1848),
    ("a05dcb1eee64df7e1adaab87e7729c3ec08bec04", "Entrega_DIO_Transfer_Learning.ipynb", 959),
    ("b8b7dab9bfd48ec3271f51d94abd6907fd345b80", "KolektorSDD2_DIO_Comparativo.ipynb", 948),
}


def read_git_line(commit: str, path: str, line: int) -> str:
    content = subprocess.check_output(
        ["git", "show", f"{commit}:{path}"], stderr=subprocess.DEVNULL, text=True,
        encoding="utf-8",
    )
    return content.splitlines()[line - 1]


def is_reviewed_png(item: dict, read_line=read_git_line) -> bool:
    try:
        if item.get("DetectorName") != "Box" or item.get("Verified") is not False:
            return False
        meta = item["SourceMetadata"]["Data"]["Git"]
        location = (meta["commit"], meta["file"], meta["line"])
        if location not in ALLOWED:
            return False
        raw = item.get("Raw", "")
        if not isinstance(raw, str) or not re.fullmatch(r"[A-Za-z0-9]{32}", raw):
            return False
        line = read_line(*location).strip().removesuffix(",")
        field = json.loads("{" + line + "}")
        if set(field) != {"image/png"} or not isinstance(field["image/png"], str):
            return False
        encoded = "".join(field["image/png"].split())
        png = base64.b64decode(encoded, validate=True)
        return (
            png.startswith(b"\x89PNG\r\n\x1a\n")
            and hashlib.sha256(png).hexdigest() == PNG_SHA256
            and any(match.group(1) == raw for match in re.finditer(
                r"box.{0,40}?\b([A-Za-z0-9]{32})\b", encoded, re.IGNORECASE | re.DOTALL
            ))
        )
    except (KeyError, TypeError, ValueError, IndexError, OSError,
            subprocess.SubprocessError, binascii.Error):
        return False


def evaluate(report: Path, status: int) -> int:
    if status not in (0, 183):
        print("TruffleHog execution failed; report withheld.")
        return status if 0 < status < 256 else 1
    try:
        findings = [json.loads(line) for line in report.read_text(encoding="utf-8").splitlines()
                    if line.strip()]
        if status == 0:
            return 0 if not findings else 1
        if not findings or not all(isinstance(item, dict) for item in findings):
            return 1
        reviewed = sum(is_reviewed_png(item) for item in findings)
        print(f"Reviewed PNG matches: {reviewed}; other findings: {len(findings) - reviewed}")
        return 0 if reviewed == len(findings) else 1
    except (OSError, ValueError):
        print("Invalid report; details withheld.")
        return 1


if __name__ == "__main__":
    raise SystemExit(evaluate(Path(sys.argv[1]), int(sys.argv[2])))
