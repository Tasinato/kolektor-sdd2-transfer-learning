"""Guard direct ImageMath references in project code and notebook code cells."""
import json
import re
from pathlib import Path


def test_no_direct_imagemath_reference(repo_root: Path) -> None:
    sources = [(p, p.read_text(encoding="utf-8")) for p in (repo_root / "src").rglob("*.py")]
    for path in repo_root.rglob("*.ipynb"):
        notebook = json.loads(path.read_text(encoding="utf-8"))
        for cell in notebook.get("cells", []):
            if cell.get("cell_type") == "code":
                source = cell.get("source", "")
                sources.append((path, "".join(source) if isinstance(source, list) else source))
    for path, source in sources:
        assert not re.search(r"\bImageMath\b", source), f"Review ImageMath use in {path.name}"
