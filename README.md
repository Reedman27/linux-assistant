# Linux Assistant

A local, low-spec-friendly Linux help assistant. It merges two earlier projects
(`gentoo-wiki-puller` and `ai-model-training`) into one pipeline:

```
            ┌────────────► ingest ──► ChromaDB ──┐   (RAG: always-fresh answers)
harvest ────┤                                    ├──► chat
 (wikis +   └────────────► train ───► LoRA ──────┘   (fine-tuned TinyLlama)
  guide)
```

One harvester now feeds **both** approaches, and `chat` can use either model,
with or without retrieval. Designed for machines like an AMD A4 / 8 GB RAM.

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt            # harvest + RAG + Ollama chat
pip install -r requirements-train.txt      # only if you want to fine-tune (heavy)
ollama pull phi3:mini                      # only for the ollama backend
```

## Usage

```bash
python -m linux_assistant harvest            # download Gentoo, Arch, Alpine, LFS, CRUX, Slackware docs
python -m linux_assistant ingest             # build the vector index (RAG)
python -m linux_assistant chat               # Phi-3 via Ollama + RAG (default)

python -m linux_assistant train              # optional: LoRA fine-tune TinyLlama
python -m linux_assistant chat --backend lora            # tuned TinyLlama + RAG
python -m linux_assistant chat --backend lora --no-rag   # tuned TinyLlama alone

python -m linux_assistant update             # harvest + ingest (run weekly, e.g. from cron)
python -m linux_assistant harvest --only gentoo arch     # a subset of sources
```

Add or remove documentation sources in `linux_assistant/config.py`.
`data/base_guide.txt` (the static Gentoo install guide) is always included.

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

## License

GNU Affero General Public License v3.0 (see `LICENSE`). Anyone who distributes this
program, a modified version, or runs a modified version as a network service, must
also release their source under the same license. `data/base_guide.txt` comes from
https://github.com/sergibarroso/gentoo_install and remains under that project's own terms.
