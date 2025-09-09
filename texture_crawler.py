#!/usr/bin/env python3
"""
Texture crawler for collecting "old book texture" images from the web.

Features
- Takes seed URLs (e.g., Wikimedia Commons category pages)
- Respects robots.txt per domain
- Polite rate limiting and retries
- Filters URLs to common image types; optional keyword filtering
- Deduplicates by SHA256 content hash
- Saves images and metadata JSONL

Usage examples
- Crawl a Wikimedia Commons category (recommended, permissive licenses):
  python3 texture_crawler.py --seeds "https://commons.wikimedia.org/wiki/Category:Paper_textures" "https://commons.wikimedia.org/wiki/Category:Blank_pages" --out downloads/background --keywords "old,book,parchment,texture,codex,manuscript,folio,loffelholz" --max-count 120 --robots off

Dependencies
- requests, beautifulsoup4
  pip install requests beautifulsoup4

Notes
- Always review and comply with each site's Terms of Service and license.
- Wikimedia Commons media are typically freely licensed but check per-file licenses.

Robots policy
- --robots strict  : Disallow crawl if robots.txt can't be fetched (safest)
- --robots lenient : Assume allowed if robots.txt can't be fetched (default)
- --robots off     : Do not check robots at all (you must ensure compliance)

Additionally you can bypass robots per domain using --allow-domains (comma-separated),
e.g. --allow-domains commons.wikimedia.org,wikimedia.org
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import re
import sys
import time
import urllib.parse as urlparse
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Set, Tuple

import requests
from bs4 import BeautifulSoup
from urllib import robotparser
import unicodedata


IMG_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".tif", ".tiff"}
DEFAULT_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/119.0 Safari/537.36"
)


@dataclass
class DownloadItem:
    page_url: str
    image_url: str
    title: Optional[str] = None


def norm_url(base: str, href: str) -> Optional[str]:
    if not href:
        return None
    href = href.strip()
    # Skip anchors and javascript:void
    if href.startswith("#") or href.lower().startswith("javascript:"):
        return None
    return urlparse.urljoin(base, href)


def is_image_url(u: str) -> bool:
    try:
        path = urlparse.urlparse(u).path
        ext = Path(path).suffix.lower()
        return ext in IMG_EXTS
    except Exception:
        return False


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


class RobotsCache:
    def __init__(self, ua: str, mode: str = "lenient", allow_domains: Optional[Set[str]] = None):
        self.ua = ua
        self.mode = mode  # 'strict' | 'lenient' | 'off'
        self.allow_domains = {d.lower() for d in (allow_domains or set())}
        self.cache: dict[str, robotparser.RobotFileParser] = {}

    def allowed(self, url: str) -> bool:
        if self.mode == "off":
            return True
        parsed = urlparse.urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        host = parsed.netloc.lower()
        if host in self.allow_domains:
            return True
        rp = self.cache.get(origin)
        if rp is None:
            rp = robotparser.RobotFileParser()
            rp.set_url(urlparse.urljoin(origin, "/robots.txt"))
            try:
                rp.read()
            except Exception:
                # If robots can't be fetched
                self.cache[origin] = rp
                return self.mode == "lenient"
            self.cache[origin] = rp
        try:
            return rp.can_fetch(self.ua, url)
        except Exception:
            return self.mode == "lenient"


class Session:
    def __init__(self, ua: str, timeout: float, delay: float, retries: int):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": ua})
        self.timeout = timeout
        self.delay = delay
        self.retries = retries
        self.last_request_ts = 0.0

    def _sleep_if_needed(self):
        now = time.time()
        elapsed = now - self.last_request_ts
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self.last_request_ts = time.time()

    def get(self, url: str, stream: bool = False) -> Optional[requests.Response]:
        for i in range(self.retries):
            try:
                self._sleep_if_needed()
                resp = self.s.get(url, timeout=self.timeout, stream=stream)
                if resp.status_code == 200:
                    return resp
                # Retry on transient 5xx
                if 500 <= resp.status_code < 600:
                    continue
                return None
            except Exception:
                if i == self.retries - 1:
                    return None
        return None


def parse_images_from_html(base_url: str, html: str) -> List[Tuple[str, Optional[str]]]:
    """Return list of (image_url, title) discovered on the page."""
    soup = BeautifulSoup(html, "html.parser")
    found: list[Tuple[str, Optional[str]]] = []

    # <img> tags
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        # Prefer largest in srcset if present
        srcset = img.get("srcset")
        if srcset:
            try:
                # Choose the last candidate (usually largest)
                candidates = [s.strip().split(" ")[0] for s in srcset.split(",") if s.strip()]
                if candidates:
                    src = candidates[-1]
            except Exception:
                pass
        u = norm_url(base_url, src) if src else None
        if u and is_image_url(u):
            found.append((u, img.get("alt") or img.get("title")))

    # <a href> directly to image files
    for a in soup.find_all("a"):
        href = a.get("href")
        u = norm_url(base_url, href) if href else None
        if u and is_image_url(u):
            found.append((u, a.get("title")))

    # Inline styles with background-image: url(...)
    style_url_re = re.compile(r"url\(([^)]+)\)")
    for el in soup.find_all(style=True):
        style = el.get("style", "")
        for match in style_url_re.findall(style):
            m = match.strip().strip('"\'')
            u = norm_url(base_url, m)
            if u and is_image_url(u):
                found.append((u, el.get("title")))

    # Wikimedia Commons category special-case: follow file pages to original
    parsed = urlparse.urlparse(base_url)
    if parsed.netloc.endswith("commons.wikimedia.org") and "/wiki/Category:" in parsed.path:
        for a in soup.select('a[href^="/wiki/File:"]'):
            file_page = norm_url(base_url, a.get("href"))
            if not file_page:
                continue
            found.append((file_page + "#__FOLLOW_FILE_PAGE__", a.get("title")))

    return found


def extract_commons_original(session: Session, robots: RobotsCache, file_page_url: str) -> Optional[str]:
    """On a Wikimedia Commons File: page, extract the original file URL."""
    if not robots.allowed(file_page_url):
        return None
    resp = session.get(file_page_url)
    if not resp:
        return None
    soup = BeautifulSoup(resp.text, "html.parser")

    # 1) Look for Special:Redirect/file links (safe canonical way)
    for a in soup.select('a[href*="Special:Redirect/file"]'):
        u = norm_url(file_page_url, a.get("href"))
        if u:
            return u

    # 2) Direct links to upload.wikimedia.org
    for a in soup.find_all("a"):
        href = a.get("href")
        if not href:
            continue
        u = norm_url(file_page_url, href)
        if not u:
            continue
        if "//upload.wikimedia.org/" in u and is_image_url(u):
            return u
    return None


def sha256_bytes(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


def download_image(session: Session, robots: RobotsCache, item: DownloadItem, min_bytes: int = 40_000) -> Optional[Tuple[bytes, str]]:
    url = item.image_url
    # Follow special marker for Commons file pages
    if url.endswith("#__FOLLOW_FILE_PAGE__"):
        file_page = url[:-len("#__FOLLOW_FILE_PAGE__")]
        orig = extract_commons_original(session, robots, file_page)
        if not orig:
            return None
        url = orig

    if not robots.allowed(url):
        return None

    resp = session.get(url, stream=True)
    if not resp:
        return None
    ctype = resp.headers.get("Content-Type", "").lower()
    if "image" not in ctype:
        return None
    # Read content
    try:
        data = resp.content
    except Exception:
        try:
            data = resp.raw.read()
        except Exception:
            return None
    if len(data) < min_bytes:
        return None
    # Determine extension from URL or content-type
    parsed = urlparse.urlparse(url)
    ext = Path(parsed.path).suffix.lower()
    if ext not in IMG_EXTS:
        # Map from content-type
        if "jpeg" in ctype:
            ext = ".jpg"
        elif "png" in ctype:
            ext = ".png"
        elif "webp" in ctype:
            ext = ".webp"
        elif "tiff" in ctype or "tif" in ctype:
            ext = ".tif"
        else:
            ext = ".img"
    return data, ext


def save_image(out_dir: Path, data: bytes, ext: str, item: DownloadItem) -> Path:
    digest = sha256_bytes(data)
    fname = f"{digest[:16]}{ext}"
    fpath = out_dir / fname
    if not fpath.exists():
        fpath.write_bytes(data)
    meta = {
        "file": fname,
        "sha256": digest,
        "src_page": item.page_url,
        "src_image": item.image_url,
        "title": item.title,
    }
    with (out_dir / "metadata.jsonl").open("a", encoding="utf-8") as mh:
        mh.write(json.dumps(meta, ensure_ascii=False) + "\n")
    return fpath


def crawl(
    seeds: List[str],
    out: Path,
    keywords: Optional[Set[str]] = None,
    ua: str = DEFAULT_UA,
    delay: float = 1.0,
    timeout: float = 20.0,
    retries: int = 3,
    max_count: Optional[int] = None,
    robots_mode: str = "lenient",
    allow_domains: Optional[Set[str]] = None,
) -> None:
    ensure_dir(out)
    session = Session(ua=ua, timeout=timeout, delay=delay, retries=retries)
    robots = RobotsCache(ua=ua, mode=robots_mode, allow_domains=allow_domains)

    seen_urls: Set[str] = set()
    downloaded: int = 0

    for seed in seeds:
        if max_count is not None and downloaded >= max_count:
            break
        if not robots.allowed(seed):
            print(f"[robots] Disallowed: {seed} (mode={robots_mode})")
            continue
        resp = session.get(seed)
        if not resp:
            print(f"[skip] Failed to fetch seed: {seed}")
            continue
        images = parse_images_from_html(seed, resp.text)
        print(f"[seed] {seed} -> {len(images)} candidates")

        def fold_text(s: str) -> str:
            if not s:
                return ""
            # URL-decode then normalize and strip diacritics
            s = urlparse.unquote(s)
            s = unicodedata.normalize('NFKD', s)
            s = ''.join(ch for ch in s if not unicodedata.combining(ch))
            return s.lower()

        # Normalize keywords once for this seed
        folded_keywords = {fold_text(k) for k in (keywords or set())}

        for img_url, title in images:
            if max_count is not None and downloaded >= max_count:
                break

            # Keyword filter (on URL or title)
            if folded_keywords:
                text = img_url + " " + (title or "")
                text_folded = fold_text(text)
                if not any(k in text_folded for k in folded_keywords):
                    continue

            # Normalize: for Commons file pages marker, dedupe on the page URL portion
            dedupe_key = img_url
            if img_url.endswith("#__FOLLOW_FILE_PAGE__"):
                dedupe_key = img_url[:-len("#__FOLLOW_FILE_PAGE__")]
            if dedupe_key in seen_urls:
                continue
            seen_urls.add(dedupe_key)

            item = DownloadItem(page_url=seed, image_url=img_url, title=title)
            res = download_image(session, robots, item)
            if not res:
                continue
            data, ext = res
            save_image(out, data, ext, item)
            downloaded += 1
            print(f"[ok] {downloaded:04d} saved ({len(data)//1024} KB) -> {item.image_url}")

    print(f"Done. Downloaded {downloaded} file(s) to {out}")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Crawl and download texture images from seed pages")
    ap.add_argument(
        "--seeds",
        nargs="*",
        default=[],
        help="Seed page URLs to scan for images (e.g., Wikimedia Commons category page)",
    )
    ap.add_argument(
        "--wikimedia-category",
        dest="wm_cat",
        default=None,
        help="Convenience: Wikimedia Commons category name (e.g., 'Paper_textures')",
    )
    ap.add_argument(
        "--out",
        default="downloads/old_book_textures",
        help="Output directory to store images and metadata",
    )
    ap.add_argument(
        "--keywords",
        default="old,book,texture,paper,parchment,aged,manuscript",
        help="Comma-separated keywords required to appear in URL or title; set empty to disable",
    )
    ap.add_argument("--delay", type=float, default=1.0, help="Delay between requests (seconds)")
    ap.add_argument("--timeout", type=float, default=20.0, help="Request timeout (seconds)")
    ap.add_argument("--retries", type=int, default=3, help="HTTP retries per request")
    ap.add_argument("--max-count", type=int, default=50, help="Stop after saving this many files (0=unlimited)")
    ap.add_argument(
        "--robots",
        choices=["strict", "lenient", "off"],
        default="lenient",
        help="Robots policy: strict (default-safest), lenient (default), or off",
    )
    ap.add_argument(
        "--allow-domains",
        default="",
        help="Comma-separated domains to bypass robots checks (e.g., commons.wikimedia.org)",
    )
    return ap.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> None:
    args = parse_args(argv)
    seeds: List[str] = list(args.seeds or [])
    if args.wm_cat:
        cat = args.wm_cat
        if not cat.startswith("Category:"):
            cat = "Category:" + cat
        seeds.append(f"https://commons.wikimedia.org/wiki/{urlparse.quote(cat)}")

    if not seeds:
        print("No seeds provided. Example: --wikimedia-category Paper_textures")
        return

    out_dir = Path(args.out)
    kw = set()
    if args.keywords:
        kw = {k.strip() for k in args.keywords.split(',') if k.strip()}

    max_count = None if args.max_count == 0 else int(args.max_count)

    allow_domains: Set[str] = set()
    if args.allow_domains:
        allow_domains = {d.strip().lower() for d in args.allow_domains.split(',') if d.strip()}

    crawl(
        seeds=seeds,
        out=out_dir,
        keywords=kw if kw else None,
        delay=float(args.delay),
        timeout=float(args.timeout),
        retries=int(args.retries),
        max_count=max_count,
        robots_mode=args.robots,
        allow_domains=allow_domains if allow_domains else None,
    )


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
