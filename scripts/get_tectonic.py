# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = []
# ///
"""Download the Tectonic LaTeX engine into ~/.job-hunt/bin (one time). Prints the binary path.

Usage: uv run get_tectonic.py
"""
from __future__ import annotations

import io
import json
import os
import platform
import stat
import tarfile
import urllib.request
import zipfile
from pathlib import Path

API = "https://api.github.com/repos/tectonic-typesetting/tectonic/releases/latest"
TRIPLES = {
    ("darwin", "arm64"): "aarch64-apple-darwin", ("darwin", "x86_64"): "x86_64-apple-darwin",
    ("windows", "amd64"): "x86_64-pc-windows-msvc", ("windows", "arm64"): "x86_64-pc-windows-msvc",
    ("linux", "x86_64"): "x86_64-unknown-linux-musl", ("linux", "aarch64"): "aarch64-unknown-linux-musl",
}
BIN = Path.home() / ".job-hunt" / "bin"


def pick_asset(assets: list[dict], system: str, machine: str) -> dict:
    triple = TRIPLES.get((system.lower(), machine.lower()))
    if not triple:
        raise RuntimeError(f"no Tectonic build for {system}/{machine}")
    for a in assets:
        n = a["name"]
        if triple in n and (n.endswith(".tar.gz") or n.endswith(".zip")):
            return a
    raise RuntimeError(f"no Tectonic download for {triple}")


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "job-hunt-plugin/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main() -> None:
    release = json.loads(get(API))
    asset = pick_asset(release["assets"], platform.system(), platform.machine())
    data = get(asset["browser_download_url"])
    BIN.mkdir(parents=True, exist_ok=True)
    exe = "tectonic.exe" if os.name == "nt" else "tectonic"
    if asset["name"].endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            member = next(m for m in z.namelist() if m.endswith(exe))
            (BIN / exe).write_bytes(z.read(member))
    else:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
            member = next(m for m in t.getmembers() if m.name.endswith(exe))
            (BIN / exe).write_bytes(t.extractfile(member).read())
    (BIN / exe).chmod((BIN / exe).stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(BIN / exe)


if __name__ == "__main__":
    main()
