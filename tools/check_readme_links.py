#!/usr/bin/env python3
"""Check README links and verify the publication-safe repository wiki draft.

Install the parser with python -m pip install markdown-it-py==3.0.0 mdurl==0.1.2.
Third-party URLs are not fetched. Main-tree wiki links are verified with Git.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import cache
from html.parser import HTMLParser
import json
import mimetypes
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import unicodedata
import wiki_legacy_anchors as legacy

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



WIKI = ROOT / "docs/wiki"
WIKI_READINESS = ROOT / "docs/review/LIVE_WIKI_PUBLISH_READINESS.md"
PROJECT = "/mattdrum/Scribe/"
REPO_URL = "https://github.com" + PROJECT
BLOB_MAIN = REPO_URL + "blob/main/"
RAW_MAIN = "https://raw.githubusercontent.com" + PROJECT + "main/"
FILE_MAGIC = b"\x89SCRB\r\n\x1a"
SLUG = re.compile(r"[\w-]+\Z")
OID = re.compile(r"[0-9a-f]{7,40}\Z", re.I)
CALLSIGN = re.compile(r"(?<![A-Za-z0-9])(?:[AKNW][A-Z]?|[A-Z][A-Z0-9])\d[A-Z]{2,3}(?![A-Za-z0-9])")
ABOUT_CREDITS = {"K4" + "MBD", "DK7ZB"}
ALLOWED_CALLS = set("W1AW K2XYZ WA4XAB KA0XTT W1QTH K4XYZ N4XYZ".split())
SIZE_LABEL = re.compile(r"\[([^\]\n]+?)\]\(([^\s)]+\.sbrd(?:\?[^\s)]*)?)\)")
SIZE = re.compile(r"\b(\d[\d,]*)\s*(?:B|bytes?)\b", re.I)
GALLERY_ASSET = re.compile(r'(src="|\]\()(docs/media/readme-v2/[^)"\s]+|docs/review/README_COSTS\.md)')
WIKI_NAV = (
    "Home", "Getting-Started", "Samples-Gallery", "Hands-On", "Editor",
    "Card-Types", "Exchanges", "Maps", "QUILL", "Licensing-and-Amateur-Rules",
    "Profiles-and-Compatibility", "Concepts", "Format-Reference", "FAQ",
    "Glossary", "Contributing", "Brand-and-Media", "About",
)
LEGACY_PAGES = (
    "3D", "Animation", "Audio", "Dictionaries", "Equipment-Dictionary",
    "FM-Bulletin", "File-Format", "Lexicon", "Libraries", "Mismatch-Policy",
    "Opcodes", "QUILL-HF", "QUILL-V", "Records", "References-and-Threads",
    "Registry", "Schematics", "Scribe", "Security", "Starter-Pack", "Transport",
)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True)


@cache
def tree_entry(base, path):
    result = git("cat-file", "-t", f"{base}:{path}")
    return result.stdout.decode().strip() if result.returncode == 0 else None


@cache
def tree_blob(base, path):
    result = git("show", f"{base}:{path}")
    if result.returncode:
        raise ValueError(f"unreadable main asset: {path}")
    return result.stdout


@cache
def on_main(oid, base):
    commit = git("rev-parse", "--verify", oid + "^{commit}")
    return commit.returncode == 0 and git(
        "merge-base", "--is-ancestor", commit.stdout.decode().strip(), base
    ).returncode == 0


@cache
def main_anchor(base, path, fragment):
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / PurePosixPath(path).name
        file.write_bytes(tree_blob(base, path))
        return fragment_exists(file, fragment)


def readme_block(readme, marker):
    start, end = (f"<!-- {marker}:{side} -->" for side in ("start", "end"))
    if readme.count(start) != 1 or readme.count(end) != 1:
        raise ValueError(f"missing or duplicated README marker {marker!r}")
    before_end = readme.split(start, 1)[1].split(end, 1)
    if len(before_end) != 2:
        raise ValueError(f"misordered README marker {marker!r}")
    return before_end[0].strip()


def wiki_gallery(readme):
    """Mirror the generated README rows; change only the URL form and headings."""
    summary = readme_block(readme, "readme-cost-summary")
    gallery = readme_block(readme, "readme-v2:gallery")

    def absolute(match):
        prefix, path = match.groups()
        return prefix + (RAW_MAIN if prefix == 'src="' else BLOB_MAIN) + path

    def convert(text):
        return GALLERY_ASSET.sub(absolute, text)

    return (
        "# Examples\n\n"
        "These are the same renders, native files, and measured comparisons as the "
        f"[repository README]({BLOB_MAIN}README.md#gallery). Exchange illustrations "
        "show the sequence; the airtime estimate counts its individual messages. "
        "The examples are for offline practice.\n\n"
        "[Hands-on exercises](Hands-On) · [Card types](Card-Types) · [Exchanges](Exchanges)\n\n"
        "## Summary\n\n" + convert(summary) + "\n\n"
        "## Rendered examples and downloads\n\n" + convert(gallery) + "\n"
    )


def wiki_target(parsed, ref, base, slugs, doc, source_line):
    path, fragment = unquote(parsed.path), unquote(parsed.fragment)
    if not parsed.scheme and not parsed.netloc:
        target = doc if not path else slugs.get(path) if SLUG.fullmatch(path) else None
        if target is None or target.stem == "Page-Map" or ref.image:
            return True, "expected a wiki slug or explicit HTTPS repository URL"
        if fragment and fragment not in scan_markdown(target)[1]:
            return True, f"missing wiki anchor {fragment!r}"
        return True, ""

    host = parsed.netloc.lower()
    if host not in {"github.com", "raw.githubusercontent.com"} or not path.lower().startswith(PROJECT.lower()):
        return False, ""
    if parsed.scheme != "https":
        return True, "repository links must use HTTPS"
    route = path[len(PROJECT):].strip("/")
    parts = route.split("/") if route else []
    if host == "raw.githubusercontent.com":
        if len(parts) < 2:
            return True, "malformed raw asset URL"
        mode, revision, *rest = "blob", *parts
        if revision != "main" and not (OID.fullmatch(revision) and on_main(revision, base)):
            return True, "raw asset pin is not reachable from main"
    elif parts and parts[0] in {"blob", "tree"}:
        if len(parts) < 3 or parts[1] != "main":
            return True, "repository files must use an explicit main URL"
        mode, revision, *rest = parts
        if ref.image:
            return True, "embed a raw main-tree image, not a GitHub HTML page"
    elif parts and parts[0] == "wiki":
        return True, "use wiki slugs for internal navigation"
    else:
        return False, ""

    commit = base if revision == "main" else revision
    file = "/".join(rest)
    if not file or tree_entry(commit, file) != mode:
        return True, f"missing {mode} target on main: {file}"
    if ref.image and (not (mimetypes.guess_type(file)[0] or "").startswith("image/") or not tree_blob(commit, file)):
        return True, f"source is empty or not an image: {file}"
    if fragment and (mode != "blob" or not main_anchor(commit, file, fragment)):
        return True, f"missing repository anchor {fragment!r}"
    if file.endswith(".sbrd"):
        for label, url in SIZE_LABEL.findall(source_line):
            if url == ref.url and (match := SIZE.search(label)):
                claimed, actual = int(match[1].replace(",", "")), len(tree_blob(commit, file))
                if claimed != actual:
                    return True, f"declared {claimed} B; main has {actual} B"
    return True, ""


def wiki_gallery_sizes(base, gallery):
    """Check the mirrored totals against actual landed objects, including exchanges."""
    manifest = json.loads(tree_blob(base, "docs/media/readme-v2/examples.json"))
    summary = dict(re.findall(r"(?m)^\| \[[^]\n]+\]\(#([\w-]+)\) \| ([\d,]+) B \|", gallery))
    problems = []
    for row in manifest["examples"]:
        slug = row["id"]
        payloads = [tree_blob(base, path) for path in row["source"]]
        if not payloads or any(not data.startswith(FILE_MAGIC) for data in payloads):
            problems.append(f"{slug}: source is not a native SCRIBE file")
            continue
        disk = sum(map(len, payloads))
        carried = disk - len(payloads) * len(FILE_MAGIC)
        detail = readme_block(gallery, f"readme-cost-detail-{slug}")
        figures = re.search(r"\*\*([\d,]+) B SCRIBE on disk \(([\d,]+) B stream\)", detail)
        if (not figures or tuple(int(x.replace(",", "")) for x in figures.groups()) != (disk, carried)
                or int(summary.get(slug, "0").replace(",", "")) != disk):
            problems.append(f"{slug}: byte claims do not match the landed files")
    return problems


def check_wiki(base, expected_gallery):
    checked = external = 0
    problems = []
    paths = sorted(WIKI.glob("*.md"))
    slugs = {p.stem: p for p in paths}
    if "Page-Map" in slugs:
        problems.append("docs/wiki/Page-Map.md is repository-only migration history")
    for slug in (*WIKI_NAV, *LEGACY_PAGES, "_Sidebar"):
        if slug not in slugs:
            problems.append(f"missing wiki page {slug}")
    if "_Sidebar" in slugs:
        nav = tuple(urlsplit(link.url).path for link in scan_markdown(slugs["_Sidebar"])[0])
        if nav != WIKI_NAV:
            problems.append("docs/wiki/_Sidebar.md: navigation order or membership changed")
    if (gallery := slugs.get("Samples-Gallery")) and legacy.strip_generated(gallery.read_text(encoding="utf-8")) != expected_gallery:
        problems.append("docs/wiki/Samples-Gallery.md: out of sync (run tools/check_readme_links.py --sync-wiki-gallery)")
    if gallery:
        try:
            problems.extend(wiki_gallery_sizes(base, gallery.read_text(encoding="utf-8")))
        except (KeyError, ValueError) as exc:
            problems.append(f"docs/wiki/Samples-Gallery.md: {exc}")
    home = slugs.get("Home")
    if home and not any(
        url.startswith(BLOB_MAIN + "samples/hero/hero.sbrd") and SIZE.search(label)
        for label, url in SIZE_LABEL.findall(home.read_text(encoding="utf-8"))
    ):
        problems.append("Home.md: missing measured hero file size by its native download")
    for doc in paths:
        lines = doc.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            if "SCRIBE-1.0-draft" in line or "federalregister.gov/documents/2026/08/14/2026-16615/" in line:
                problems.append(f"{doc.name}:{number}: obsolete live-wiki link")
        for number, line in enumerate(lines, 1):
            prose = re.sub(r"https?://[^\s)>]+", "", line)
            for m in CALLSIGN.finditer(prose):
                call = m[0]
                synthetic = re.fullmatch(r"[AKNW][A-Z][0-9]X[A-Z]{2}", call)
                credit = call in ABOUT_CREDITS and doc.stem == "About"
                if call not in ALLOWED_CALLS and not (synthetic or credit):
                    problems.append(f"{doc.name}:{number}: unapproved example callsign {call}")
        for ref in scan_markdown(doc)[0]:
            try:
                parsed = urlsplit(ref.url)
                local, reason = wiki_target(parsed, ref, base, slugs, doc, lines[ref.line-1])
            except (ValueError, IndexError) as exc:
                local, reason = True, f"invalid link: {exc}"
            checked += int(local)
            external += int(not local)
            if reason:
                problems.append(f"{doc.name}:{ref.line}: {reason} ({ref.url!r})")
    return len(paths), checked, external, problems


def check_legacy_wiki_anchors(slugs, rows, expected):
    resolved, problems = 0, []
    for (page, frag), (target, anchor) in rows.items():
        if page not in slugs or frag not in scan_markdown(slugs[page])[1]:
            problems.append(f"missing legacy wiki bookmark {page}#{frag}")
        elif target not in slugs or anchor not in scan_markdown(slugs[target])[1]:
            problems.append(f"missing replacement for {page}#{frag}: {target}#{anchor}")
        else:
            resolved += 1
    for page, path in slugs.items():
        if path.read_text(encoding="utf-8") != expected[page]:
            problems.append(f"{path.name}: out-of-date bookmark anchors or pointers")
    return resolved, problems


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wiki-only", action="store_true", help="skip root README link checks")
    cli.add_argument("--include-untracked", action="store_true", help="include unstaged new files")
    cli.add_argument("--base", default="origin/main", help="main ref used by published wiki links")
    cli.add_argument("--sync-wiki-gallery", action="store_true", help="refresh Examples from generated README blocks")
    cli.add_argument("--sync-wiki-anchors", action="store_true", help="refresh legacy bookmark aliases and pointers")
    args = cli.parse_args()
    resolved = git("rev-parse", "--verify", args.base + "^{commit}")
    if resolved.returncode:
        cli.error(f"cannot resolve {args.base!r}; fetch main first")
    base = resolved.stdout.decode().strip()
    expected_gallery = wiki_gallery((ROOT / "README.md").read_text(encoding="utf-8"))
    slugs = {p.stem: p for p in WIKI.glob("*.md")}
    texts = {page: path.read_text(encoding="utf-8") for page, path in slugs.items()}
    if args.sync_wiki_gallery:
        texts["Samples-Gallery"] = expected_gallery
    try:
        rows = legacy.read_rows(WIKI_READINESS.read_text(encoding="utf-8"))
        expected = legacy.add_aliases(texts, rows, github_slug)
    except ValueError as error:
        cli.error(str(error))
    if args.sync_wiki_gallery or args.sync_wiki_anchors:
        for page, body in expected.items():
            p = slugs[page]
            if p.read_text(encoding="utf-8") != body:
                p.write_text(body, encoding="utf-8")
    bookmarks, bookmark_problems = check_legacy_wiki_anchors(slugs, rows, expected)
    paths = [] if args.wiki_only else ["README.md"]
    local, remote, problems = check(paths, args.include_untracked)
    n, wiki_local, wiki_remote, wiki_problems = check_wiki(base, expected_gallery)
    problems.extend(wiki_problems)
    problems.extend(bookmark_problems)
    for problem in problems:
        print(problem)
    print(f"{bookmarks}/{len(rows)} legacy wiki bookmarks resolve")
    print(f"{n} wiki pages, {wiki_local} wiki/main URLs, {local} branch-local README URLs, "
          f"{wiki_remote + remote} external URLs not fetched; {len(problems)} failures")
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
