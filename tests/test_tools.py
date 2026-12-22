import bz2
import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from wikokit.download import download
from wikokit.dump import profile, read_dump
from wikokit.samples import sample


XML = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">
<siteinfo><dbname>ruwiktionary</dbname></siteinfo>
<page><title>дом</title><ns>0</ns><id>1</id>
<revision><id>4</id><text>Дом &amp; {{test}}</text></revision></page>
<page><title>Дом</title><ns>0</ns><id>2</id><redirect title="дом"/>
<revision><id>5</id><text/></revision></page>
<page><title>Шаблон:test</title><ns>10</ns><id>3</id>
<revision><id>6</id><text>x</text></revision></page></mediawiki>""".encode()
NAME = "ruwiktionary-20261201-pages-articles.xml.bz2"
ARCHIVE = bz2.compress(XML)
STATUS = json.dumps({"jobs": {"articles": {"status": "done", "files": {
    NAME: {"size": len(ARCHIVE)}
}}}}).encode()


class ToolsTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_xml(self):
        wiki, pages = read_dump(BytesIO(XML))
        self.assertEqual(wiki, "ruwiktionary")
        first, second, third = pages
        self.assertEqual(first.text, "Дом & {{test}}")
        self.assertEqual(first.revision_id, 4)
        self.assertEqual(second.redirect, first.title)
        self.assertEqual(third.ns, 10)
        data = profile(BytesIO(XML))
        self.assertEqual(data["pages"], 3)
        self.assertEqual(data["namespaces"][0]["redirects"], 1)

    def test_reject_history(self):
        revision = b"<revision><id>42</id><text/></revision>"
        with self.assertRaises(ValueError):
            profile(BytesIO(XML.replace(b"</page>", revision + b"</page>")))

    def test_samples_by_date(self):
        folder = self.root / "ruwiktionary"
        folder.mkdir()
        (folder / "titles.txt").write_text("дом\nmissing\n", encoding="utf-8")
        for date in ("20261201", "20270101"):
            source = self.root / NAME.replace("20261201", date)
            source.write_bytes(ARCHIVE)
            path = sample(source, self.root)
            self.assertEqual(path, folder / date / "cases.json")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["source"], source.name)
            self.assertEqual(data["missing"], ["missing"])
            self.assertEqual([p["page_id"] for p in data["pages"]], [1])
        self.assertTrue((folder / "20261201/cases.json").exists())

    @patch("wikokit.download.fetch")
    def test_download_and_reuse(self, fetch):
        fetch.side_effect = [BytesIO(STATUS), BytesIO(ARCHIVE), BytesIO(STATUS)]
        target = download("ruwiktionary", "20261201", self.root)
        self.assertEqual(target.read_bytes(), ARCHIVE)
        self.assertEqual(download("ruwiktionary", "20261201", self.root), target)
        self.assertEqual(fetch.call_count, 3)

    @patch("wikokit.download.fetch")
    def test_incomplete_download(self, fetch):
        fetch.side_effect = [BytesIO(STATUS), BytesIO(ARCHIVE[:-1])]
        with self.assertRaises(ValueError):
            download("ruwiktionary", "20261201", self.root)
        self.assertFalse(any(p.is_file() for p in self.root.rglob("*")))

    @patch("wikokit.download.fetch")
    def test_invalid_request(self, fetch):
        for wiki, date in [("../ruwiktionary", "20261201"), ("enwiktionary", "20260231")]:
            with self.assertRaises(ValueError):
                download(wiki, date, self.root)
        fetch.assert_not_called()
