import json

import db_ops

JOBS = [{"id": "aaa", "title": "A", "visaTag": True, "score": 3},
        {"id": "bbb", "title": "B", "visaTag": False, "score": 1}]


def test_new_and_existing():
    ops = db_ops.build_ops(JOBS, [{"id": "bbb", "version": 7}], "2026-12-16")
    new, old = ops
    assert new == {"op": "set", "path": "jobs/aaa",
                   "data": {"id": "aaa", "title": "A", "score": 3, "updated": "2026-12-16",
                            "status": "new", "added": "2026-12-16"}}
    assert old["op"] == "merge" and old["ifVersion"] == 7
    assert "status" not in old["data"] and "added" not in old["data"] and "visaTag" not in old["data"]


def test_existing_job_merges_only_search_fields():
    job = {"id": "x", "title": "T", "company": "C", "description": "d", "score": 4, "reasons": [], "visa": "tag",
           "yearsAsked": 3, "langRequired": None, "url": "https://x"}
    (op,) = db_ops.build_ops([job], [{"id": "x", "version": 2}], "2026-12-16")
    assert set(op["data"]) == {"score", "reasons", "yearsAsked", "visa", "langRequired", "updated"}


def test_description_cut_to_600():
    (op,) = db_ops.build_ops([{"id": "x", "description": "y" * 1500}], [], "2026-12-16")
    assert len(op["data"]["description"]) == 600


def test_batches_of_20():
    ops = [{"op": "set", "path": f"jobs/{i}", "data": {}} for i in range(50)]
    assert [len(b) for b in db_ops.batches(ops)] == [20, 20, 10]


def test_cli_writes_batch_files(tmp_path, capsys):
    jobs = [{"id": f"j{i}", "title": "T", "score": 1} for i in range(45)]
    (tmp_path / "jobs.json").write_text(json.dumps({"jobs": jobs, "sources": {}, "found": 45}))
    (tmp_path / "existing.json").write_text("[]")
    db_ops.main([str(tmp_path / "jobs.json"), str(tmp_path / "existing.json"), str(tmp_path / "out"),
                 "--today", "2026-12-16"])
    files = sorted((tmp_path / "out").glob("batch-*.json"))
    assert [f.name for f in files] == ["batch-01.json", "batch-02.json", "batch-03.json"]
    assert [len(json.loads(f.read_text())) for f in files] == [20, 20, 5]
    assert "\n" in files[0].read_text()  # indented, not one line
    assert "batch-03.json" in capsys.readouterr().out


def test_cli_expands_tilde(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    (tmp_path / "jobs.json").write_text(json.dumps({"jobs": [{"id": "a"}]}))
    (tmp_path / "existing.json").write_text("[]")
    db_ops.main(["~/jobs.json", "~/existing.json", "~/out"])
    assert (tmp_path / "out" / "batch-01.json").exists()


def test_doc_files_match_ops(tmp_path):
    ops = [{"op": "merge", "path": "jobs/a", "ifVersion": 3, "data": {"score": 1}}]
    index = json.loads(db_ops.write_doc_files(tmp_path, ops).read_text())
    assert index[0]["path"] == "jobs/a" and index[0]["ifVersion"] == 3 and "data" not in index[0]
    assert json.loads(open(index[0]["file_path"]).read()) == {"score": 1}


def test_reposted_job_keeps_applied_status():
    existing = [{"id": "old", "version": 4, "company": "Proton", "title": "Backend Engineer", "place": "Paris",
                 "url": "https://proton.me/1", "status": "applied"}]
    jobs = [{"id": "new1", "company": "Proton AG", "title": "Backend Engineer (H/F)", "place": "Paris", "url": "https://i.co/9"},
            {"id": "new2", "company": "Proton", "title": "Data Engineer", "place": "Paris", "url": "https://i.co/8"}]
    a, b = db_ops.build_ops(jobs, existing, "2026-12-22")
    assert a["path"] == "jobs/old" and a["op"] == "merge" and "status" not in a["data"]
    assert b["path"] == "jobs/new2" and b["op"] == "set"


def test_existing_from_saved_list(tmp_path):
    f = tmp_path / "existing.txt"
    f.write_text('{"notice": "x", "id": "a", "version": 2, "data": {"company": "C", "status": "saved"}}\n')
    assert db_ops.load_existing(f) == [{"company": "C", "status": "saved", "id": "a", "version": 2}]
