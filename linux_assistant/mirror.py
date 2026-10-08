"""Optional stage: keep browsable copies of the docs, with their CSS, using HTTrack.

`harvest` saves plain text for the AI. `mirror` saves the original pages (styled, with
images and stylesheets, links rewritten to work offline) so people can read them too.
Output: data/mirror/<source>/... plus a generated data/mirror/index.html.

HTTrack is a system package (not a pip package). If it is missing, `mirror` offers to
install it from your distro's official repositories (see installer.py) and asks first.
"""
import html
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from . import config
from .installer import ensure_httrack

MIRRORED_FROM = re.compile(r"<!-- Mirrored from (\S+) by HTTrack")
TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def mirrorable(urls) -> list:
    """Drop URLs that are raw text files (nothing to style)."""
    return [u for u in urls if urlsplit(u).netloc not in config.MIRROR_SKIP_HOSTS]


def build_command(urls, mirror_dir: Path, cache_dir: Path) -> list:
    """The httrack command line for one source.

    Filters are evaluated in order and the last match wins: everything is denied,
    then only the listed pages and same-host assets (CSS, JS, images, fonts) are
    allowed. So it fetches exactly the pages we harvest, fully styled, and never
    wanders off to other pages.
    """
    hosts = sorted({urlsplit(u).netloc for u in urls})
    filters = ["-*"]
    for host in hosts:
        for ext in config.MIRROR_ASSET_EXTENSIONS:
            filters += [f"+{host}/*.{ext}", f"+{host}/*.{ext}?*"]
        filters.append(f"+{host}/*load.php*")  # MediaWiki CSS/JS bundles
    for url in urls:
        parts = urlsplit(url)
        filters.append(f"+{parts.netloc}{parts.path or '/'}")
    return [
        "httrack", *urls,
        "-O", f"{mirror_dir},{cache_dir}",
        *filters,
        f"-r{config.MIRROR_DEPTH}",
        "-n",  # also fetch assets "near" a page
        "-c1",  # one connection at a time
        "-s2",  # obey robots.txt
        f"-A{config.MIRROR_MAX_RATE}",
        "-F", config.USER_AGENT,
        "-I0",  # we generate our own index
        "-q", "-%v0",  # no prompts, quiet
    ]


def mirror(sources=None, out_dir: Path = None, cache_dir: Path = None, runner=subprocess.run,
           assume_yes: bool = False) -> dict:
    """Mirror every source. Returns {source: output_dir}. Re-running updates in place."""
    if not ensure_httrack(assume_yes=assume_yes):
        raise SystemExit("HTTrack is not installed; cannot mirror.")
    sources = sources or config.SOURCES
    out_dir = Path(out_dir or config.MIRROR_DIR)
    cache_dir = Path(cache_dir or config.MIRROR_CACHE_DIR)

    done = {}
    for name, urls in sources.items():
        urls = mirrorable(urls)
        if not urls:
            print(f"--- {name}: nothing to mirror (raw text only)")
            continue
        print(f"--- Mirroring {name.upper()} ({len(urls)} pages) ---")
        target, cache = out_dir / name, cache_dir / name
        target.mkdir(parents=True, exist_ok=True)
        cache.mkdir(parents=True, exist_ok=True)
        result = runner(build_command(urls, target, cache))
        if result.returncode != 0:
            print(f"  ! httrack exited with {result.returncode} for {name}")
        done[name] = target
    build_index(out_dir, sources)
    return done


def build_index(out_dir: Path = None, sources=None) -> Path:
    """Write out_dir/index.html listing every mirrored page, grouped by source."""
    out_dir = Path(out_dir or config.MIRROR_DIR)
    sources = sources or config.SOURCES
    originals = {}
    for urls in sources.values():
        for u in urls:
            parts = urlsplit(u)
            originals[f"{parts.netloc}{parts.path}".rstrip("/")] = u

    sections = []
    for src_dir in sorted(p for p in out_dir.iterdir() if p.is_dir()) if out_dir.exists() else []:
        items = []
        for page in sorted(src_dir.rglob("*.html")):
            text = page.read_text(encoding="utf-8", errors="replace")
            title = TITLE.search(text)
            label = re.sub(r"\s+", " ", title.group(1)).strip() if title else page.stem
            origin = MIRRORED_FROM.search(text)
            original = None
            if origin:
                key = origin.group(1).rstrip("/")
                original = originals.get(key, "https://" + key)
            href = page.relative_to(out_dir).as_posix()
            link = f'<a href="{html.escape(href)}">{html.escape(label)}</a>'
            if original:
                link += f' <small>(<a href="{html.escape(original)}">original</a>)</small>'
            items.append(f"<li>{link}</li>")
        if items:
            sections.append(f"<h2>{html.escape(src_dir.name)}</h2>\n<ul>\n" + "\n".join(items) + "\n</ul>")

    page = INDEX_TEMPLATE.format(body="\n".join(sections) or "<p>Nothing mirrored yet.</p>")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "index.html"
    path.write_text(page, encoding="utf-8")
    print(f"Wrote {path} ({len(sections)} sources)")
    return path


def serve(port: int = 8000, host: str = "127.0.0.1", directory: Path = None):
    """Serve the mirror over HTTP (use --host 0.0.0.0 to share it on your LAN)."""
    import functools
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    directory = Path(directory or config.MIRROR_DIR)
    if not (directory / "index.html").exists():
        raise SystemExit("Nothing to serve. Run `python -m linux_assistant mirror` first.")
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(directory))
    with ThreadingHTTPServer((host, port), handler) as httpd:
        print(f"Serving docs at http://{host}:{port}/  (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()


INDEX_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Linux docs mirror</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 52rem; margin: 2rem auto; padding: 0 1rem; }}
h2 {{ margin-top: 2rem; border-bottom: 1px solid #8884; text-transform: capitalize; }}
ul {{ padding-left: 1.2rem; }} small {{ opacity: .7; }}
</style></head><body>
<h1>Linux docs mirror</h1>
<p>Offline copies of third-party documentation, kept for reading. Each page keeps its original
styling and has an <em>original</em> link; the content belongs to its respective projects and
licenses.</p>
{body}
</body></html>
"""
