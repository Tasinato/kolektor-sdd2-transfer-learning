"""Run pip-audit with a time-limited, version-specific Pillow exception."""
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REVIEW_BY = "2027-01-27"
ADVISORY = "GHSA-rr9w-vmjp-9cg9"
PIN = "Pillow==13.0.0"


def main() -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    requirements = ROOT / "requirements-infra.txt"
    pins = requirements.read_text(encoding="utf-8").splitlines()
    if today >= REVIEW_BY or PIN not in pins:
        print("Pillow exception expired or version changed. Review and remove the exception.", flush=True)
        return 1
    print(f"Temporary exception {ADVISORY}; review before {REVIEW_BY}.", flush=True)
    return subprocess.call([
        sys.executable, "-m", "pip_audit", "-r", str(requirements),
        "--ignore-vuln", ADVISORY,
    ])


if __name__ == "__main__":
    raise SystemExit(main())
