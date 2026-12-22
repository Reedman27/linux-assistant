"""Stage 1: fetch docs once, save clean paragraph-per-line text files.

The same files feed both the RAG index (ingest) and LoRA training (train).
"""
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from . import config

NOISE_TAGS = ["script", "style", "nav", "footer", "header", "aside", "form"]
EDIT_MARKER = re.compile(r"\[\s*edit\s*\]", re.IGNORECASE)


def extract_text(html):
    """Return cleaned text from a page (str or bytes), or None if no content is found.

    Prefers the MediaWiki content div (Gentoo, Arch, Alpine, NixOS wiki, ...), then
    a <main> element (mdBook docs such as Void's), and falls back to <body> for
    plain sites (LFS, CRUX, Slackware, man pages, skarnet.org, ...).
    """
    soup = BeautifulSoup(html, "html.parser")
    content = soup.find(id="mw-content-text") or soup.find("main") or soup.body
    if content is None:
        return None
    for el in content(NOISE_TAGS):
        el.extract()
    text = content.get_text(separator="\n", strip=True)
    return clean_text(text) or None


def clean_text(text: str) -> str:
    """Python version of the old `sed` cleanup step: collapse whitespace, drop
    '[edit]' markers and blank lines. One paragraph per line is preserved so the
    trainer sees many samples per page instead of one truncated mega-line."""
    lines = []
    for line in text.splitlines():
        line = EDIT_MARKER.sub("", line)
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def fetch(url: str, session=None):
    """GET a URL and return its text content, or None on any failure."""
    getter = session.get if session else requests.get
    try:
        res = getter(url, timeout=config.REQUEST_TIMEOUT)
        res.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"  ! {url}: {e}")
        return None
    ctype = res.headers.get("Content-Type", "")
    if isinstance(ctype, str) and ctype.lower().startswith("text/plain"):
        # raw README/markdown (raw.githubusercontent.com): not HTML, so don't parse it
        # as HTML or "<service-name>" style placeholders would be stripped as tags.
        text = clean_text(res.text) or None
    elif "charset" in str(ctype).lower():
        text = extract_text(res.text)
    else:
        # With no declared charset requests assumes Latin-1, which garbles UTF-8 pages
        # (systemd's man pages, for one). Given bytes, BeautifulSoup works it out itself.
        text = extract_text(res.content)
    if text is None:
        print(f"  ! {url}: no main content found")
    return text


def harvest(sources=None, out_dir: Path = None, delay: float = None) -> dict:
    """Fetch every URL of every source. Returns {source_name: path_written}.

    Sources that fail entirely keep their previous file (if any), so a flaky
    network never wipes an existing corpus.
    """
    sources = sources or config.SOURCES
    out_dir = Path(out_dir or config.RAW_DIR)
    delay = config.REQUEST_DELAY_SECONDS if delay is None else delay
    out_dir.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers["User-Agent"] = config.USER_AGENT

    written = {}
    for name, urls in sources.items():
        print(f"--- Harvesting {name.upper()} ---")
        pages = []
        for url in urls:
            print(f"  fetching {url}")
            text = fetch(url, session)
            if text:
                pages.append(text)
            time.sleep(delay)
        if not pages:
            print(f"  no pages retrieved for {name}; keeping any existing file")
            continue
        path = out_dir / f"{name}.txt"
        path.write_text("\n\n".join(pages), encoding="utf-8")
        written[name] = path
        print(f"  saved {path.name} ({len(pages)}/{len(urls)} pages)")
    return written


def load_corpus(raw_dir: Path = None, local_docs: dict = None) -> dict:
    """Return {name: text} for every harvested file plus the local static docs."""
    raw_dir = Path(raw_dir or config.RAW_DIR)
    local_docs = config.LOCAL_DOCS if local_docs is None else local_docs
    corpus = {}
    if raw_dir.exists():
        for p in sorted(raw_dir.glob("*.txt")):
            corpus[p.stem] = p.read_text(encoding="utf-8")
    for name, p in local_docs.items():
        p = Path(p)
        if p.exists():
            corpus[name] = p.read_text(encoding="utf-8")
    return corpus
