#!/usr/bin/env python3
"""Check branch-local links and image sources in README.md and docs/wiki.

Install the parser with python -m pip install markdown-it-py==3.0.0 mdurl==0.1.2.
Remote URLs are not fetched. A pinned URL on another commit is not branch-local.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import cache
from html.parser import HTMLParser
import mimetypes
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import unicodedata
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
MD = MarkdownIt("commonmark", {"html": True}).enable(("table", "strikethrough"))
MARKDOWN = {".md", ".markdown"}
IMAGE_ATTRS = {"img": ("src", "data-src"), "source": ("src",), "video": ("poster",)}
SOURCE_LINES = re.compile(r"L(\d+)(?:-L(\d+))?\Z")


@dataclass(frozen=True)
class Link:
    line: int
    url: str
    image: bool = False


def srcset_urls(value):
    """Read each candidate URL, preserving commas inside a data URL."""
    i = 0
    while i < len(value):
        while i < len(value) and (value[i].isspace() or value[i] == ","):
            i += 1
        start = i
        data = value.startswith("data:", start)
        while i < len(value) and not value[i].isspace() and (data or value[i] != ","):
            i += 1
        url = value[start:i]
        if url:
            yield url.rstrip(",")
        if url.endswith(","):
            continue
        while i < len(value) and value[i] != ",":
            i += 1


class HTMLLinks(HTMLParser):
    def __init__(self, first_line=1):
        super().__init__(convert_charrefs=True)
        self.first_line = first_line
        self.links: list[Link] = []
        self.anchors: set[str] = set()
        self.text: list[str] = []

    def handle_data(self, data):
        self.text.append(data)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        line = self.first_line + self.getpos()[0] - 1
        for key in IMAGE_ATTRS.get(tag, ()):
            if attrs.get(key) is not None:
                self.links.append(Link(line, attrs[key], True))
        if tag in {"img", "source"}:
            for url in srcset_urls(attrs.get("srcset") or ""):
                self.links.append(Link(line, url, True))
        if tag in {"a", "area"} and attrs.get("href") is not None:
            self.links.append(Link(line, attrs["href"]))
        if attrs.get("id"):
            self.anchors.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.anchors.add(attrs["name"])


def html_scan(text, first_line=1):
    parser = HTMLLinks(first_line)
    parser.feed(text)
    parser.close()
    return parser


def github_slug(title):
    """Use GitHub's documented lowercase, punctuation and space rules."""
    return "".join(
        "-" if c == " " else c
        for c in title.lower()
        if c in "-_ " or unicodedata.category(c)[0] in "LMN"
    )


@cache
def scan_markdown(path):
    links = []
    anchors = set()
    heading_anchors = set()
    heading = False
    line = 1
    for token in MD.parse(path.read_text(encoding="utf-8")):
        if token.map is not None:
            line = token.map[0] + 1
        if token.type == "heading_open":
            heading = True
        elif token.type == "heading_close":
            heading = False
        elif token.type == "html_block":
            html = html_scan(token.content, line)
            links.extend(html.links)
            anchors.update(html.anchors)
        elif token.type == "inline":
            if heading:
                title = "".join(html_scan(MD.renderInline(token.content)).text)
                base = github_slug(title)
                slug, suffix = base, 0
                while slug in heading_anchors:
                    suffix += 1
                    slug = f"{base}-{suffix}"
                heading_anchors.add(slug)
            inline_line = line
            for child in token.children or ():
                if child.type == "link_open":
                    links.append(Link(inline_line, child.attrGet("href") or ""))
                elif child.type == "image":
                    links.append(Link(inline_line, child.attrGet("src") or "", True))
                elif child.type == "html_inline":
                    html = html_scan(child.content, inline_line)
                    links.extend(html.links)
                    anchors.update(html.anchors)
                    inline_line += child.content.count("\n")
                elif child.type in {"softbreak", "hardbreak"}:
                    inline_line += 1
    return links, anchors | heading_anchors


def indexed_files(include_untracked):
    args = ["git", "ls-files", "--cached", "-z"]
    if include_untracked:
        args.extend(("--others", "--exclude-standard"))
    result = subprocess.check_output(args, cwd=ROOT)
    return {s.decode("utf-8") for s in result.split(b"\0") if s}


def fragment_exists(target, fragment):
    suffix = target.suffix.lower()
    if suffix in MARKDOWN and fragment in scan_markdown(target)[1]:
        return True
    if suffix in {".html", ".htm", ".svg"}:
        return fragment in html_scan(target.read_text(encoding="utf-8")).anchors
    match = SOURCE_LINES.fullmatch(fragment)
    if match:
        first, last = int(match[1]), int(match[2] or match[1])
        return 1 <= first <= last <= len(target.read_bytes().splitlines())
    # PDFs, media fragments and other application-specific fragments aren't
    # interpreted here. Their linked file still has to exist on this branch.
    return suffix not in MARKDOWN


def check(paths, include_untracked=False):
    indexed = indexed_files(include_untracked)
    directories = {str(parent) for path in indexed for parent in PurePosixPath(path).parents}
    problems = []
    local_count = remote_count = 0
    for doc in paths:
        parent = str(PurePosixPath(doc).parent)
        for ref in scan_markdown(ROOT / doc)[0]:
            try:
                parsed = urlsplit(ref.url)
            except ValueError:
                problems.append(f"{doc}:{ref.line}: invalid URL {ref.url!r}")
                continue
            if parsed.scheme or parsed.netloc:
                remote_count += 1
                continue
            local_count += 1
            raw_path = unquote(parsed.path)
            path = posixpath.normpath(
                (raw_path.lstrip("/") if raw_path.startswith("/") else posixpath.join(parent, raw_path))
                if raw_path else doc
            )
            target = ROOT / path
            image_target = ref.image and not raw_path
            if image_target or path == ".." or path.startswith("../") or "\\" in path:
                reason = "invalid repository image or link path"
            elif target.is_file() and path in indexed:
                if raw_path.endswith("/"):
                    reason = f"file linked as a directory: {path}"
                elif ref.image and (not (mimetypes.guess_type(target.name)[0] or "").startswith("image/")
                                    or not target.stat().st_size):
                    reason = f"image source is empty or not an image file: {path}"
                elif parsed.fragment and not fragment_exists(target, unquote(parsed.fragment)):
                    reason = f"missing anchor {unquote(parsed.fragment)!r} in {path}"
                else:
                    continue
            elif not ref.image and target.is_dir() and path in directories and not parsed.fragment:
                continue
            else:
                reason = f"missing {'image' if ref.image else 'link target'} {path}"
            problems.append(f"{doc}:{ref.line}: {reason} ({ref.url!r})")
    return local_count, remote_count, problems


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wiki-only", action="store_true", help="skip the root README")
    cli.add_argument("--include-untracked", action="store_true", help="include new local files before staging")
    args = cli.parse_args()
    paths = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs/wiki").rglob("*.md"))
    if not args.wiki_only:
        paths.insert(0, "README.md")
    local, remote, problems = check(paths, args.include_untracked)
    for problem in problems:
        print(problem)
    print(f"{len(paths)} documents, {local} repository-local URLs, {remote} external URLs not fetched; "
          f"{len(problems)} broken links or images")
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
