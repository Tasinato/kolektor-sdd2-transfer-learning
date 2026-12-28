"""Regression tests for the narrowly scoped historical PNG exception."""
import base64
import hashlib
import json

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "filter_trufflehog", Path(__file__).resolve().parents[1] / "security" / "filter_trufflehog.py"
)
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


def test_only_reviewed_png_is_accepted(monkeypatch):
    encoded = base64.b64encode(b"\x89PNG\r\n\x1a\n" + bytes(4)).decode() + "box/" + "A" * 32
    png = base64.b64decode(encoded)
    monkeypatch.setattr(policy, "PNG_SHA256", hashlib.sha256(png).hexdigest())
    commit, path, line = next(iter(policy.ALLOWED))
    finding = {
        "DetectorName": "Box",
        "Verified": False,
        "Raw": "A" * 32,
        "SourceMetadata": {"Data": {"Git": {"commit": commit, "file": path, "line": line}}},
    }
    read_line = lambda *args: '"image/png": ' + json.dumps(encoded) + ","
    assert policy.is_reviewed_png(finding, read_line)
    assert not policy.is_reviewed_png({**finding, "DetectorName": "Other"}, read_line)
    assert not policy.is_reviewed_png({**finding, "Verified": True}, read_line)
    assert not policy.is_reviewed_png({**finding, "Raw": "Z" * 32}, read_line)
    assert not policy.is_reviewed_png(finding, lambda *args: '"text/plain": "other"')
    monkeypatch.setattr(policy, "PNG_SHA256", "0" * 64)
    assert not policy.is_reviewed_png(finding, read_line)


def test_unreviewed_or_invalid_reports_fail(tmp_path):
    report = tmp_path / "report.jsonl"
    report.write_text('{"DetectorName": "Box"}\n')
    assert policy.evaluate(report, 183) != 0
    report.write_text("invalid json\n")
    assert policy.evaluate(report, 183) != 0
    report.write_text("")
    assert policy.evaluate(report, 183) != 0
    assert policy.evaluate(report, 0) == 0
    assert policy.evaluate(report, 125) != 0
