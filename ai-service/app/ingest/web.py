"""Fetch and clean a web page (e.g. RMB's geohazards monitoring page) into blocks."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.ingest.pdf_extract import Block

USER_AGENT = "baza-rmb-ingest/0.1 (+knowledge-base refresh)"

_CONTENT_TAGS = ["h1", "h2", "h3", "h4", "h5", "p", "li", "td", "th", "blockquote"]
# countdown timers ("00 Days", "12 Hours")
# and pagination links ("1 2 3 … >") carry no information
_NOISE = re.compile(r"^(\d+\s+(days?|hours?|minutes?|seconds?)|(?=.*[\s<>…»«])[\d\s<>…»«|.]+)$", re.I)


def fetch_html(url: str, timeout: float = 30.0) -> str:
    with httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as c:
        r = c.get(url)
        r.raise_for_status()
        return r.text


def download_file(url: str, dst, attempts: int = 6, timeout: float = 120.0) -> int:
    """Download a public source document (e.g. a PDF on rmb.gov.rw) to `dst`.

    The RMB web server sometimes closes the connection mid-download, so this resumes with HTTP
    Range requests, checks the final size against Content-Length, and only then moves the file
    into place (a half-downloaded PDF is never left at `dst`). Returns the number of bytes.
    """
    import time
    from pathlib import Path

    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(dst.name + ".part")
    part.unlink(missing_ok=True)
    expected: int | None = None
    with httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as c:
        for attempt in range(1, attempts + 1):
            have = part.stat().st_size if part.exists() else 0
            headers = {"Range": f"bytes={have}-"} if have else {}
            try:
                with c.stream("GET", url, headers=headers) as r:
                    r.raise_for_status()
                    if have and r.status_code != 206:  # server ignored the range: start again
                        have = 0
                        part.unlink(missing_ok=True)
                    if r.status_code == 200 and r.headers.get("content-length"):
                        expected = int(r.headers["content-length"])
                    elif r.status_code == 206 and "/" in r.headers.get("content-range", ""):
                        total = r.headers["content-range"].rsplit("/", 1)[1]
                        expected = int(total) if total.isdigit() else expected
                    with open(part, "ab") as f:
                        for chunk in r.iter_bytes(1 << 16):
                            f.write(chunk)
                size = part.stat().st_size
                if expected is None or size >= expected:
                    part.replace(dst)
                    return size
            except (httpx.TransportError, httpx.HTTPStatusError) as e:
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500 and e.response.status_code != 416:
                    raise
            time.sleep(min(2 * attempt, 10))
    part.unlink(missing_ok=True)
    raise RuntimeError(f"download incomplete after {attempts} attempts: {url}")


def html_to_blocks(html: str, base_url: str | None = None) -> tuple[list[Block], str | None]:
    """Return content blocks (headings marked bold) and the page title.

    Links to PDF documents that are not inside a content tag (e.g. the download lists on
    rmb.gov.rw/publications/*) are kept as "<title> (PDF: <url>)" so the assistant can point to them.
    """
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else None
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "form", "aside", "iframe", "svg"]):
        tag.decompose()
    root = (soup.find("main") or soup.find(attrs={"role": "main"}) or soup.find(id="content")
            or soup.find(class_="main-content") or soup.body or soup)

    blocks: list[Block] = []
    seen: set[str] = set()
    for el in root.find_all(_CONTENT_TAGS):
        # skip containers whose text is already captured by a nested content tag
        if el.find(_CONTENT_TAGS):
            continue
        text = " ".join(el.get_text(" ", strip=True).split())
        if not text or text in seen or _NOISE.match(text):
            continue
        seen.add(text)
        blocks.append(Block(page=1, text=text, bold=el.name.startswith("h")))
    for a in root.find_all("a", href=True):
        href = a["href"].strip()
        if not href.lower().endswith(".pdf") or a.find_parent(_CONTENT_TAGS):
            continue
        text = " ".join(a.get_text(" ", strip=True).split()) or href.rsplit("/", 1)[-1]
        url = urljoin(base_url, href) if base_url else href
        line = f"{text} (PDF: {url})"
        if line not in seen:
            seen.add(line)
            blocks.append(Block(page=1, text=line, bold=False))
    return blocks, title


def content_hash(blocks: list[Block]) -> str:
    return hashlib.sha256("\n".join(b.text for b in blocks).encode()).hexdigest()
