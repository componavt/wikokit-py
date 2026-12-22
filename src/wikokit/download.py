"""Download a dated Wikimedia articles dump independently of the reader."""

import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen


def fetch(url: str):
    request = Request(url, headers={
        "User-Agent": "wikokit-py (https://github.com/componavt/wikokit-py)"
    })
    return urlopen(request, timeout=90)


def check_file(path: Path, size: int) -> None:
    if path.stat().st_size != size:
        raise ValueError(f"Unexpected size for {path}, expected {size} bytes")
    with path.open("rb") as stream:
        if stream.read(3) != b"BZh":
            raise ValueError(f"Expected a bzip2 archive at {path}")


def download(wiki: str, date: str, root: Path = Path("data/dumps")) -> Path:
    if not re.fullmatch(r"[a-z][a-z0-9_-]*wiktionary", wiki):
        raise ValueError("Expected a Wikimedia database name such as ruwiktionary")
    if not re.fullmatch(r"[0-9]{8}", date):
        raise ValueError("Expected a date in YYYYMMDD format")
    datetime.strptime(date, "%Y%m%d")
    name = f"{wiki}-{date}-pages-articles.xml.bz2"
    base = f"https://dumps.wikimedia.org/{wiki}/{date}"
    with fetch(f"{base}/dumpstatus.json") as response:
        jobs = json.load(response)["jobs"]
    size = next((job["files"][name]["size"] for job in jobs.values()
                 if job.get("status") == "done" and name in job.get("files", {})), None)
    if not size:
        raise ValueError(f"No completed dump for {name}")

    target = root / wiki / date / name
    if target.exists():
        check_file(target, size)
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".bz2.part")
    output = partial.open("xb")
    try:
        with output, fetch(f"{base}/{name}") as response:
            shutil.copyfileobj(response, output, 1024 * 1024)
        check_file(partial, size)
        partial.rename(target)
    finally:
        partial.unlink(missing_ok=True)
    return target
