"""Tests for the vertical-drama-starter bundled skill.

Covers the load-bearing piece: ``scripts/asserted_replace.py`` must abort the
whole batch when a declared hit count does not match, and must classify
punctuation-only edits apart from substantive ones.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "creative" / "vertical-drama-starter"
SCRIPT = SKILL_DIR / "scripts" / "asserted_replace.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("vds_replace", SCRIPT)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_skill_layout():
    assert (SKILL_DIR / "SKILL.md").is_file()
    for name in ("script-lock.md", "shot-prompt.md", "qa-redlines.md", "ffmpeg-finish.md"):
        assert (SKILL_DIR / "references" / name).is_file(), name


def test_description_contract():
    head = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    desc = next(l for l in head.splitlines() if l.startswith("description:")).split(":", 1)[1].strip()
    desc = desc.strip('"').strip("'")
    assert len(desc) <= 60 and desc.endswith(".")


def test_apply_fixes_counts(mod):
    text = "他叫陈老师。陈老师来了。"
    fixes = [{"old": "陈老师", "new": "徐默", "count": 2, "why": "改名"}]
    out, report = mod.apply_fixes(text, fixes)
    assert out == "他叫徐默。徐默来了。"
    assert report[0]["hits"] == 2


def test_apply_fixes_mismatch_aborts(mod):
    text = "他叫陈老师。"
    fixes = [{"old": "陈老师", "new": "徐默", "count": 3, "why": "改名"}]
    with pytest.raises(ValueError):
        mod.apply_fixes(text, fixes)


def test_diff_summary_separates_punctuation(mod):
    a = ["他叫陈老师。", "陈老师来了"]
    b = ["他叫陈老师。", "陈老师来了。"]
    s = mod.diff_summary(a, b)
    assert s["substantive_lines"] == []
    assert s["punctuation_only_lines"] == [2]


def test_cli_refuses_in_place_overwrite(mod, tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("陈老师来了", encoding="utf-8")
    fixes = tmp_path / "fixes.json"
    fixes.write_text(json.dumps([{"old": "陈老师", "new": "徐默", "count": 1}]), encoding="utf-8")
    assert mod.main([str(src), str(src), "--fixes", str(fixes)]) == 2
    assert src.read_text(encoding="utf-8") == "陈老师来了"


def test_cli_dry_run_writes_nothing(mod, tmp_path):
    src = tmp_path / "a.txt"
    out = tmp_path / "b.txt"
    src.write_text("陈老师来了", encoding="utf-8")
    fixes = tmp_path / "fixes.json"
    fixes.write_text(json.dumps([{"old": "陈老师", "new": "徐默", "count": 1}]), encoding="utf-8")
    assert mod.main([str(src), str(out), "--fixes", str(fixes), "--dry-run"]) == 0
    assert not out.exists()
