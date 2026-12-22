# wikokit-py

Python tools for extracting structured lexical data from Russian and English
Wiktionary XML dumps. The planned output is a separate set of CSV files per
edition, covering all languages described in that edition.

The current tools download, inspect and sample dumps. Lexical parsing and CSV
export are still under development.

## Getting started

Use Python 3.11 or later. Run from the repository root in a virtual environment.

```sh
python -m pip install -e .
wikokit download ruwiktionary --date 20261201
wikokit download enwiktionary --date 20261201
```

Only the download command needs network access. It checks the published file
size and bzip2 signature and keeps the original Wikimedia filename. Dates are
explicit. Existing matching archives are reused.

## Inspect a local dump

```sh
dump=data/dumps/ruwiktionary/20261201/ruwiktionary-20261201-pages-articles.xml.bz2
wikokit profile "$dump"
```

The profiler streams a local current-revision XML or XML.bz2 file. It prints
page counts, redirects (included in page counts) and UTF-8 text sizes by
namespace. A full pass also exercises decompression and XML parsing.

## Build a local regression sample

Create `work/samples/ruwiktionary/titles.txt` with one exact page title per
line. Use a separate list under `work/samples/enwiktionary/` for English
Wiktionary. Include namespace prefixes for templates and modules.

```sh
wikokit sample "$dump"
```

The command reads a dated pages-articles file and writes
`work/samples/ruwiktionary/20261201/cases.json`. It records the source
filename, page and revision IDs, raw text and missing titles. Rerunning for
the same snapshot replaces its sample. A different date gets a separate
directory. Dumps and samples are local and excluded from Git.

## Tests

```sh
python -m unittest discover -s tests
```
