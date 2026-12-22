"""Command line tools for working with Wiktionary dumps."""

import argparse
import json
from http.client import HTTPException
from pathlib import Path
from xml.etree.ElementTree import ParseError

from .download import download
from .dump import open_dump, profile
from .samples import sample


def main():
    parser = argparse.ArgumentParser(prog="wikokit")
    commands = parser.add_subparsers(dest="command", required=True)
    get = commands.add_parser("download", help="Download one dated pages-articles dump")
    get.add_argument("wiki", help="Database name, e.g. ruwiktionary")
    get.add_argument("--date", required=True, metavar="YYYYMMDD")
    inspect = commands.add_parser("profile", help="Count local XML pages by namespace")
    inspect.add_argument("path", type=Path)
    select = commands.add_parser("sample", help="Extract local pages listed in work/samples/<wiki>/titles.txt")
    select.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "download":
            print(download(args.wiki, args.date))
        elif args.command == "profile":
            with open_dump(args.path) as stream:
                print(json.dumps(profile(stream), indent=2))
        elif args.command == "sample":
            print(sample(args.path))
    except (OSError, ValueError, EOFError, ParseError, HTTPException) as exc:
        parser.exit(1, f"wikokit: {exc}\n")
