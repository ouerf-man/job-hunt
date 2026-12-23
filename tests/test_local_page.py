import json

import local_page
import pytest

JOB = {"id": "aaa", "title": "Backend <b>Engineer</b>", "company": "Acme", "place": "France", "url": "https://x.example/1",
       "score": 9, "reasons": [{"code": "years_fit", "n": 4}, {"code": "lang_ok", "lang": "en"}]}


def run(tmp_path, *args):
    local_page.main(["--store", str(tmp_path / "jobs.json"), "--out", str(tmp_path / "Jobs.html"),
                     "--today", "2026-12-23", *args])
    return json.loads((tmp_path / "jobs.json").read_text(encoding="utf-8")), (tmp_path / "Jobs.html").read_text(encoding="utf-8")


def test_status_survives_a_new_search_and_a_repost(tmp_path):
    f = tmp_path / "found.json"
    f.write_text(json.dumps({"jobs": [JOB]}), encoding="utf-8")
    run(tmp_path, "add", str(f))
    store, _ = run(tmp_path, "status", "aaa", "applied")
    assert store["aaa"]["appliedAt"] == "2026-12-23"
    f.write_text(json.dumps({"jobs": [{**JOB, "id": "zzz", "url": "https://x.example/2", "score": 5}]}), encoding="utf-8")
    store, page = run(tmp_path, "add", str(f))
    assert list(store) == ["aaa"] and store["aaa"]["status"] == "applied" and store["aaa"]["score"] == 5
    assert "Applied (1)" in page and "To review" not in page


def test_page_escapes_job_text_and_bad_links():
    page = local_page.render({"a": {**JOB, "url": "javascript:alert(1)"}})
    assert "<b>" not in page and "javascript:" not in page and "asks for 4+ years; requires EN, you speak it" in page


def test_unknown_status_or_job_is_refused():
    with pytest.raises(SystemExit):
        local_page.set_status({"aaa": {}}, "aaa", "maybe", "2026-12-23")
    with pytest.raises(SystemExit):
        local_page.set_status({}, "nope", "saved", "2026-12-23")
