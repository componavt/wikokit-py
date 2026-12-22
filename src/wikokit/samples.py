"""Save selected pages for local parser development."""

import json
import re
from dataclasses import asdict
from pathlib import Path

from .dump import open_dump, read_dump


def sample(path: Path, root: Path = Path("work/samples")) -> Path:
    with open_dump(path) as stream:
        wiki, pages = read_dump(stream)
        match = re.fullmatch(r"([a-z][a-z0-9_-]*wiktionary)-(\d{8})-pages-articles\.xml(?:\.bz2)?", path.name)
        if not match or wiki != match[1]:
            raise ValueError("Expected a dated pages-articles filename matching siteinfo/dbname")
        folder = root / wiki
        titles = (folder / "titles.txt").read_text(encoding="utf-8").splitlines()
        wanted = {title.strip() for title in titles if title.strip()}
        if not wanted:
            raise ValueError("The title list is empty")
        selected = []
        for page in pages:
            if page.title in wanted:
                selected.append(asdict(page))
                wanted.remove(page.title)
                if not wanted:
                    break

    result = {"source": path.name, "pages": selected, "missing": sorted(wanted)}
    destination = folder / match[2] / "cases.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    temporary.replace(destination)
    return destination
