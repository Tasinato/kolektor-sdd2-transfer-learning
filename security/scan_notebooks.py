"""Scan tracked notebooks without executing them or printing matched values."""
import json
import re
import subprocess
from pathlib import Path

RULES = {
    "github-token": r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b",
    "google-token": r"\b(?:AIza[A-Za-z0-9_-]{35}|ya29\.[A-Za-z0-9_-]{15,}|1//[A-Za-z0-9_-]{20,})",
    "private-key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "drive-link": r"https?://(?:drive\.google\.com/(?:drive/(?:u/\d+/)?folders/|file/d/|open\?id=)|docs\.google\.com/(?:document|spreadsheets|presentation)/d/|colab\.research\.google\.com/drive/)[\w-]{10,}",
    "credential-literal": r"""(?i)(?:api[_-]?key|client_secret|access_token|refresh_token|password)\s*["']?\s*[:=]\s*["'][^"'\n]{12,}["']""",
    "personal-path": r"(?:/home/|/Users/|[A-Za-z]:\\Users\\)[\w.-]+[/\\]",
}
FORBIDDEN = {".db", ".sqlite", ".sqlite3", ".pem", ".key", ".p12", ".pfx", ".ckpt", ".safetensors", ".pt", ".pth", ".h5", ".keras"}

def scan(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key not in {"image/png", "image/jpeg", "image/gif"}:
                yield from scan(item)
    elif isinstance(value, list):
        if all(isinstance(item, str) for item in value):
            yield from scan("".join(value))
        else:
            for item in value:
                yield from scan(item)
    elif isinstance(value, str):
        for name, pattern in RULES.items():
            if re.search(pattern, value):
                yield name

def main():
    paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    failures = 0
    for index, name in enumerate(filter(None, paths)):
        path = Path(name)
        if path.suffix.lower() in FORBIDDEN or (path.name.startswith(".env") and path.name != ".env.example"):
            print(f"Tracked file #{index}: prohibited file type")
            failures += 1
        if path.suffix == ".ipynb":
            try:
                findings = set(scan(json.loads(path.read_text(encoding="utf-8"))))
            except (OSError, ValueError):
                findings = {"invalid-notebook"}
            for rule in sorted(findings):
                print(f"Notebook #{index}: {rule}")
                failures += 1
    print(f"Notebook/file policy findings: {failures}")
    return bool(failures)

if __name__ == "__main__":
    raise SystemExit(main())
