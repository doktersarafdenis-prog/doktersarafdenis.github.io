#!/usr/bin/env python3
"""Verify public HTML pages, sitemap, and basic publication rules.

Python 3 standard library only. Run from the repository root:

    python3 scripts/verify_site.py
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

SITE_ORIGIN = "https://doktersarafdenis.com"
SKIP_DIR_NAMES = {".git", "__pycache__", "node_modules"}
SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

EMERGENCY_119_RE = re.compile(
    r"(?is)("
    r"(?:hubungi|telepon|telpon|panggil|call|kontak|nomor|sms)\s*119\b"
    r"|\b119\b\s*(?:atau|/)\s*(?:igd|ambulans|darurat)"
    r"|(?:igd|ambulans|darurat|gawat).{0,40}\b119\b"
    r"|\b119\b.{0,40}(?:igd|ambulans|darurat|gawat)"
    r")"
)
BARE_119_RE = re.compile(r"\b119\b")
KETIK_MAU_RE = re.compile(r"ketik\s+mau\b", re.I)
CREDENTIAL_RE = re.compile(
    r"(?i)(?:password|passwd|api[_-]?key|secret[_-]?key|access[_-]?token)\s*[:=]\s*\S+"
)
ACCOUNT_LABEL_RE = re.compile(
    r"(?i)(?:no\.?\s*rek(?:ening)?|nomor\s+rekening|rekening\s+bank)"
    r"[^\n]{0,48}?\d(?:[\d.\-\s]{6,}\d)"
)
LONG_DIGIT_RE = re.compile(r"(?<!\d)\d{10,16}(?!\d)")
PUBLIC_PHONE_DIGITS = {
    "628116975050",
    "08116975050",
    "8116975050",
}


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.canonicals: list[str] = []
        self.robots: list[str] = []
        self.hrefs: list[str] = []
        self.json_ld_blocks: list[str] = []
        self._in_json_ld = False
        self._json_ld_parts: list[str] = []
        self.text_parts: list[str] = []
        self._skip_text = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key.lower(): (value or "") for key, value in attrs}
        if tag == "title":
            self.in_title = True
        if tag == "link" and "canonical" in attr.get("rel", "").lower().split():
            href = attr.get("href", "").strip()
            if href:
                self.canonicals.append(href)
        if tag == "meta" and attr.get("name", "").lower() == "robots":
            content = attr.get("content", "").strip()
            if content:
                self.robots.append(content)
        if tag in {"a", "link"}:
            href = attr.get("href", "").strip()
            if href:
                self.hrefs.append(href)
        if tag == "script" and attr.get("type", "").lower() == "application/ld+json":
            self._in_json_ld = True
            self._json_ld_parts = []
            self._skip_text = True
        elif tag in {"script", "style"}:
            self._skip_text = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "script" and self._in_json_ld:
            self.json_ld_blocks.append("".join(self._json_ld_parts).strip())
            self._in_json_ld = False
            self._json_ld_parts = []
            self._skip_text = False
        elif tag in {"script", "style"}:
            self._skip_text = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self._in_json_ld:
            self._json_ld_parts.append(data)
        elif not self._skip_text:
            self.text_parts.append(data)

    @property
    def title(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.title_parts)).strip()

    @property
    def visible_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.text_parts)).strip()

    @property
    def noindex(self) -> bool:
        return any("noindex" in value.lower() for value in self.robots)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def iter_html_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*.html")):
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        files.append(path)
    return files


def public_url_for(root: Path, html_path: Path) -> str:
    relative = html_path.relative_to(root).as_posix()
    if relative == "index.html":
        return SITE_ORIGIN + "/"
    if relative.endswith("/index.html"):
        return SITE_ORIGIN + "/" + relative[: -len("index.html")]
    return SITE_ORIGIN + "/" + relative


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path
    elif path != "/" and not Path(path).suffix:
        path = path + "/"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def is_external_or_special(href: str) -> bool:
    lowered = href.lower()
    return (
        href.startswith("#")
        or href.startswith("//")
        or lowered.startswith(
            ("http://", "https://", "mailto:", "tel:", "javascript:", "data:")
        )
    )


def resolve_internal_target(root: Path, page: Path, href: str) -> Path | None:
    raw = href.split("#", 1)[0].split("?", 1)[0].strip()
    if not raw:
        return page
    decoded = unquote(raw)
    if decoded.startswith("/"):
        candidate = (root / decoded.lstrip("/")).resolve()
    else:
        candidate = (page.parent / decoded).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def target_exists(candidate: Path) -> bool:
    if candidate.is_file():
        return True
    if candidate.is_dir() and (candidate / "index.html").is_file():
        return True
    if candidate.suffix == "" and (candidate / "index.html").is_file():
        return True
    if candidate.suffix == "" and candidate.with_suffix(".html").is_file():
        return True
    return False


def sitemap_path_to_file(root: Path, loc: str) -> Path | None:
    parsed = urlparse(loc)
    if f"{parsed.scheme}://{parsed.netloc}" != SITE_ORIGIN:
        return None
    path = unquote(parsed.path or "/")
    if path == "/":
        return root / "index.html"
    relative = path.lstrip("/")
    direct = root / relative
    if path.endswith("/") or direct.is_dir() or not Path(relative).suffix:
        return root / relative / "index.html"
    return direct


def looks_like_public_phone(digits: str) -> bool:
    return digits in PUBLIC_PHONE_DIGITS or digits.endswith("8116975050")


def check_forbidden_text(rel: str, html: str, visible: str, findings: list[str]) -> None:
    haystacks = (visible, html)
    if any(EMERGENCY_119_RE.search(text) or BARE_119_RE.search(text) for text in haystacks):
        findings.append(f"{rel}: menyebut 119; teks darurat harus mengarah ke IGD terdekat")
    if any(KETIK_MAU_RE.search(text) for text in haystacks):
        findings.append(f"{rel}: ada ajakan ketik MAU; edukasi harus terbuka tanpa kata kunci")
    if CREDENTIAL_RE.search(html):
        findings.append(f"{rel}: ada pola kredensial yang tidak boleh tampil publik")
    if ACCOUNT_LABEL_RE.search(visible) or ACCOUNT_LABEL_RE.search(html):
        findings.append(f"{rel}: ada nomor rekening atau pola rekening yang tidak boleh tampil")
    for match in LONG_DIGIT_RE.finditer(visible):
        digits = match.group(0)
        if looks_like_public_phone(digits):
            continue
        window_start = max(0, match.start() - 32)
        window = visible[window_start : match.end() + 16].lower()
        if "rekening" in window or "transfer" in window:
            findings.append(f"{rel}: ada deret angka yang menyerupai nomor rekening")
            break


def parse_page(path: Path) -> PageParser:
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


def verify(root: Path) -> list[str]:
    findings: list[str] = []
    html_files = iter_html_files(root)
    if not html_files:
        return ["tidak ada file HTML publik di repo"]

    titles: dict[str, list[str]] = defaultdict(list)
    indexable_urls: dict[str, str] = {}

    for path in html_files:
        rel = path.relative_to(root).as_posix()
        html = path.read_text(encoding="utf-8")
        page = parse_page(path)
        expected = public_url_for(root, path)

        if not page.title:
            findings.append(f"{rel}: <title> kosong atau tidak ada")
        else:
            titles[page.title].append(rel)

        if page.noindex:
            if page.canonicals:
                if len(page.canonicals) > 1:
                    findings.append(f"{rel}: ada lebih dari satu canonical")
                elif normalize_url(page.canonicals[0]) != normalize_url(expected):
                    findings.append(
                        f"{rel}: canonical {page.canonicals[0]!r} tidak sesuai {expected}"
                    )
        else:
            if not page.canonicals:
                findings.append(f"{rel}: <link rel=\"canonical\"> tidak ada")
            elif len(page.canonicals) > 1:
                findings.append(f"{rel}: ada lebih dari satu canonical")
            elif normalize_url(page.canonicals[0]) != normalize_url(expected):
                findings.append(
                    f"{rel}: canonical {page.canonicals[0]!r} tidak sesuai {expected}"
                )
            indexable_urls[normalize_url(expected)] = rel

        if not page.json_ld_blocks and not page.noindex:
            findings.append(f"{rel}: JSON-LD application/ld+json tidak ada")
        for index, block in enumerate(page.json_ld_blocks, start=1):
            if not block:
                findings.append(f"{rel}: JSON-LD #{index} kosong")
                continue
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                findings.append(f"{rel}: JSON-LD #{index} tidak valid ({exc.msg})")

        for href in page.hrefs:
            if is_external_or_special(href):
                continue
            target = resolve_internal_target(root, path, href)
            if target is None:
                findings.append(f"{rel}: tautan internal keluar dari repo: {href}")
                continue
            if not target_exists(target):
                findings.append(f"{rel}: tautan internal tidak ditemukan: {href}")

        check_forbidden_text(rel, html, page.visible_text, findings)

    for title, pages in titles.items():
        if len(pages) > 1:
            findings.append(
                "title duplikat "
                + repr(title)
                + " di "
                + ", ".join(pages)
            )

    sitemap_file = root / "sitemap.xml"
    if not sitemap_file.is_file():
        findings.append("sitemap.xml tidak ada")
        return findings

    try:
        tree = ET.parse(sitemap_file)
    except ET.ParseError as exc:
        findings.append(f"sitemap.xml tidak valid: {exc}")
        return findings

    root_tag = tree.getroot().tag
    if not root_tag.endswith("urlset"):
        findings.append("sitemap.xml harus memakai elemen urlset")

    locs: list[str] = []
    for loc_el in tree.findall(".//sm:loc", SITEMAP_NS):
        if loc_el.text and loc_el.text.strip():
            locs.append(loc_el.text.strip())
    if not locs:
        for loc_el in tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
            if loc_el.text and loc_el.text.strip():
                locs.append(loc_el.text.strip())
    if not locs:
        findings.append("sitemap.xml tidak berisi URL")

    sitemap_urls = set()
    for loc in locs:
        parsed = urlparse(loc)
        if parsed.scheme != "https" or parsed.netloc != "doktersarafdenis.com":
            findings.append(f"sitemap.xml: URL di luar situs resmi: {loc}")
            continue
        normalized = normalize_url(loc)
        if normalized in sitemap_urls:
            findings.append(f"sitemap.xml: URL duplikat {loc}")
        sitemap_urls.add(normalized)
        target = sitemap_path_to_file(root, loc)
        if target is None or not target.is_file():
            findings.append(f"sitemap.xml: URL tidak punya file HTML: {loc}")

    missing_from_sitemap = sorted(set(indexable_urls) - sitemap_urls)
    extra_in_sitemap = sorted(sitemap_urls - set(indexable_urls))
    for url in missing_from_sitemap:
        findings.append(
            f"sitemap.xml: halaman publik utama belum tercantum: {url} ({indexable_urls[url]})"
        )
    for url in extra_in_sitemap:
        findings.append(f"sitemap.xml: URL tidak cocok dengan halaman publik utama: {url}")

    return findings


def main() -> int:
    root = repo_root()
    findings = verify(root)
    html_count = len(iter_html_files(root))
    print(f"Memeriksa {html_count} file HTML publik di {root}")
    if findings:
        print(f"Ditemukan {len(findings)} masalah:")
        for item in findings:
            print(f"- {item}")
        return 1
    print("Semua pemeriksaan lulus.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
