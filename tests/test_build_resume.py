import json
import shutil
from pathlib import Path

import pytest

import build_resume
import get_tectonic

FIX = Path(__file__).parent / "fixtures" / "resume_en.json"


def test_pick_asset():
    assets = [{"name": "tectonic-0.17.0-aarch64-apple-darwin.tar.gz"},
              {"name": "tectonic-0.17.0-aarch64-apple-darwin.tar.gz.sha256"},
              {"name": "tectonic-0.17.0-x86_64-pc-windows-msvc.zip"}]
    assert get_tectonic.pick_asset(assets, "Darwin", "arm64")["name"].endswith("apple-darwin.tar.gz")
    assert get_tectonic.pick_asset(assets, "Windows", "AMD64")["name"].endswith(".zip")
    with pytest.raises(RuntimeError):
        get_tectonic.pick_asset(assets, "Plan9", "mips")


@pytest.mark.skipif(not build_resume.find_tectonic(), reason="tectonic not installed")
def test_build_passes_checks(tmp_path):
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"title": "Senior Python Engineer",
                               "description": "Python, Django, PostgreSQL, Kubernetes.",
                               "skills": ["Python", "Django", "PostgreSQL", "Kubernetes"]}))
    out = build_resume.main([str(FIX), str(tmp_path / "out"), "--job", str(job)])
    assert out["ok"], out["checks"]
    assert out["pages"] == 1
    assert "kubernetes" in out["ats"]["missingSkills"]
    assert (tmp_path / "out" / "resume.pdf").exists()


def test_safe_name():
    assert build_resume.safe_name("Acme - Ingénieur Backend H/F") == "Acme - Ingénieur Backend H-F"
    assert build_resume.safe_name('A: B*C? "D" <E> |F\\G') == "A- B-C- -D- -E- -F-G"
    assert len(build_resume.safe_name("x" * 200)) == 80
    assert build_resume.safe_name("  ..  ") == "resume"


def test_letters_finds_what_the_font_would_lose():
    lost = build_resume.letters({"name": "Łukasz", "skills": ["العربية", "SEO"]}) - build_resume.letters("Łukasz SEO")
    assert "ع" in lost and "ł" not in lost
