# Linux Assistant

> **If you are reading this on Forgejo, you cannot commit or do anything here, as these repositories are mirrors. Go to [https://github.com/Reedman27/linux-assistant](https://github.com/Reedman27/linux-assistant) instead.**

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)
![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Runs locally](https://img.shields.io/badge/runs-100%25%20local-2E8B57)

**Linux Assistant is a local, low-spec-friendly Linux help assistant.** It
harvests documentation from distro wikis and init-system manuals, then answers
your questions with retrieval (RAG), a LoRA fine-tuned TinyLlama, or both.
Designed for machines like an AMD A4 with 8 GB RAM.

| | |
|---|---|
| **Use it** | [Setup](#setup), then [Usage](#usage) (`harvest` → `ingest` → `chat`) |
| **Read the docs** | [Browsable docs](#browsable-docs-with-css) · [Documentation sources](#documentation-sources) |
| **Build on it** | [How it works](#how-it-works) · [Tests](#tests) |

---

## How it works

It merges two earlier projects (`gentoo-wiki-puller` and `ai-model-training`)
into one pipeline:

```
            ┌────────────► ingest ──► ChromaDB ──┐   (RAG: always-fresh answers)
harvest ────┤                                    ├──► chat
 (wikis +   └────────────► train ───► LoRA ──────┘   (fine-tuned TinyLlama)
  guide)
```

One harvester feeds **both** approaches, and `chat` can use either model, with
or without retrieval.

**Tech stack:** Python 3, ChromaDB, Ollama (Phi-3 mini by default), PyTorch +
LoRA for optional fine-tuning of TinyLlama, HTTrack for optional browsable
mirrors, pytest.

---

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt            # harvest + RAG + Ollama chat
pip install -r requirements-train.txt      # only if you want to fine-tune (heavy)
ollama pull phi3:mini                      # only for the ollama backend
```

## Usage

```bash
python -m linux_assistant harvest            # download all docs (distros + init systems, see below)
python -m linux_assistant ingest             # build the vector index (RAG)
python -m linux_assistant chat               # Phi-3 via Ollama + RAG (default)

python -m linux_assistant train              # optional: LoRA fine-tune TinyLlama (--epochs N, default 1)
python -m linux_assistant chat --backend lora            # tuned TinyLlama + RAG
python -m linux_assistant chat --backend lora --no-rag   # tuned TinyLlama alone

python -m linux_assistant mirror             # optional: styled, browsable copies of the docs (needs HTTrack)
python -m linux_assistant serve              # read them at http://127.0.0.1:8000/ (--port N, --host 0.0.0.0)

python -m linux_assistant update             # harvest + ingest (run weekly, e.g. from cron)
python -m linux_assistant harvest --only gentoo arch     # a subset of sources
python -m linux_assistant harvest --only nixos inits     # sources and/or groups (groups: inits, distros)
```

---

## Browsable docs (with CSS)

`harvest` keeps only plain text for the AI. To let people read the real, styled pages too,
`mirror` saves copies of them with [HTTrack](https://www.httrack.com/) (a system package). If it is missing, `mirror` looks for it
in your distro's official repositories (apt, pacman, dnf, zypper, apk, xbps, portage), shows the
exact install command and asks `Install HTTrack now? [y/N]` before running it; `mirror --yes`
skips the question. On NixOS it only prints how to add `httrack` to your config. Then run:

```bash
python -m linux_assistant mirror                  # everything, into data/mirror/
python -m linux_assistant mirror --only nixos inits
python -m linux_assistant serve --host 0.0.0.0    # or publish data/mirror/ with any web server
```

It fetches exactly the pages listed in `config.py` plus their stylesheets, scripts, images
and fonts (same host only), rewrites links so the copies work offline, and generates
`data/mirror/index.html` with a link to each page and to its original. It obeys
`robots.txt`, uses one connection and a transfer-rate cap, and skips raw markdown sources
(nothing to style). Links to pages that were not mirrored still point at the original site.
HTTrack's cache and logs go to `data/mirror-cache/`, outside the folder you publish.
Re-running updates the copies in place.

These are copies of other projects' documentation, so keep the "original" links and check
each project's license (most wikis are CC BY-SA or similar) before publishing them publicly.

## Documentation sources

| Kind | Sources |
|------|---------|
| Distros | gentoo, arch, alpine (install, apk, setup scripts, FAQ, networking, ...), nixos (NixOS manual, nix.dev language tutorial, wiki.nixos.org), chimera (full chimera-linux.org docs plus dinit-chimera and turnstile READMEs), lfs, crux, slackware |
| Init systems (`inits` group) | systemd, openrc, runit, s6 (s6, s6-rc, s6-linux-init, execline), dinit, sysvinit, busybox init, upstart, GNU shepherd, finit, daemontools, plus a general "init" overview |

Each source becomes `data/raw/<name>.txt`. A full harvest fetches ~150 pages with a
2 s delay between requests, so expect several minutes; pages that 404 are skipped and
a source that fails entirely keeps its previous file. Training uses everything in
`data/raw/`, so the bigger corpus makes `train` noticeably slower on CPU.

Add or remove documentation sources in `linux_assistant/config.py`.
`data/base_guide.txt` (the static Gentoo install guide) is always included.

---

## What changed while merging

- **Single harvester.** Wiki scraping exists once. It saves paragraph-per-line text
  in `data/raw/`, replacing the separate `sed` cleanup step.
- **Training-data fix.** The old harvester wrote each page as one giant line, and the
  trainer truncated every line to 256 tokens, so the model only ever saw the first
  ~256 tokens of each page. Pages are now split by paragraph, so the model trains on
  the whole page.
- **Idempotent ingest.** `ingest.py` used `collection.add`, which fails on re-runs
  with duplicate ids. It now `upsert`s and removes stale chunks, so weekly refreshes work.
- **Failure-safe harvesting.** HTTP errors are checked (the old harvester saved error
  pages as docs), and a failed source keeps its previous file.
- **Source labels.** Chunks carry their source, and retrieved context is shown to the
  model as `(gentoo) ...`, so the "prefer the wiki over the guide" rule can be followed.
- **RAG size.** 3 chunks are retrieved instead of 5, because TinyLlama's context window
  is 2048 tokens.
- **Lazy imports.** `torch`/`chromadb` are only loaded by the commands that need them.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

---

## Contributing

Bug reports, ideas, new documentation sources and pull requests are welcome.
Sources live in `linux_assistant/config.py`. Run `pytest` before sending a
PR.

## Bugs and support

- **Found a bug or have an idea?** [Open an issue](https://github.com/Reedman27/linux-assistant/issues).
- Linux Assistant is a personal project maintained in spare time. Help is best-effort
  and there's no support SLA.

## Project status

Linux Assistant is a personal project and changes as it's used. Answers come
from a small local model, so double-check anything it tells you before running
it as root.

## License and credits

Linux Assistant is released under the GNU Affero General Public License v3.0
(see [LICENSE](LICENSE)). Anyone who distributes this program, a modified
version, or runs a modified version as a network service, must also release
their source under the same license. © 2026 Reedman27.

- `data/base_guide.txt` comes from
  [sergibarroso/gentoo_install](https://github.com/sergibarroso/gentoo_install)
  and remains under that project's own terms.
- Harvested and mirrored pages belong to their projects; most wikis are
  CC BY-SA or similar. Check each one's license before publishing copies.

## Credits

Developed by Claude Opus (including Opus 5.6) and Claude Sonnet 5.5.
