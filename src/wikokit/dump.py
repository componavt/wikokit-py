"""Read current-revision MediaWiki exports one page at a time."""

import bz2
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO
from xml.etree import ElementTree as ET


@dataclass(frozen=True, slots=True)
class Page:
    title: str
    ns: int
    page_id: int
    revision_id: int
    redirect: str | None
    text: str


def open_dump(path: Path):
    return bz2.open(path) if path.suffix == ".bz2" else path.open("rb")


def read_dump(stream: BinaryIO) -> tuple[str, Iterator[Page]]:
    events = ET.iterparse(stream, events=("start", "end"))
    _, root = next(events)
    if root.tag != "mediawiki" and not root.tag.endswith("}mediawiki"):
        raise ValueError("Expected a MediaWiki XML export")
    prefix = root.tag.removesuffix("mediawiki")
    for event, element in events:
        if event == "end" and element.tag == prefix + "siteinfo":
            wiki = element.findtext(prefix + "dbname")
            if wiki:
                root.remove(element)
                return wiki, _pages(events, root, prefix)
            break
        if event == "start" and element.tag == prefix + "page":
            break
    raise ValueError("Missing siteinfo/dbname")


def _pages(events, root, prefix: str) -> Iterator[Page]:
    for event, element in events:
        if event != "end" or element.tag != prefix + "page":
            continue
        revisions = element.findall(prefix + "revision")
        if len(revisions) != 1:
            raise ValueError("Expected one revision per page")
        revision = revisions[0]
        if revision.find(prefix + "text") is None:
            raise ValueError("Missing revision text, expected a pages-articles dump")
        if not element.findtext(prefix + "title"):
            raise ValueError("Missing page title")
        redirect = element.find(prefix + "redirect")
        yield Page(
            element.findtext(prefix + "title"),
            int(element.findtext(prefix + "ns") or ""),
            int(element.findtext(prefix + "id") or ""),
            int(revision.findtext(prefix + "id") or ""),
            None if redirect is None else redirect.get("title"),
            revision.findtext(prefix + "text") or "",
        )
        root.remove(element)


def profile(stream: BinaryIO) -> dict:
    wiki, pages = read_dump(stream)
    counts = Counter()
    redirects = Counter()
    text_bytes = Counter()
    for page in pages:
        counts[page.ns] += 1
        redirects[page.ns] += page.redirect is not None
        text_bytes[page.ns] += len(page.text.encode())
    return {
        "wiki": wiki,
        "pages": sum(counts.values()),
        "namespaces": {
            ns: {"pages": counts[ns], "redirects": redirects[ns],
                 "text_bytes": text_bytes[ns]} for ns in sorted(counts)
        },
    }
