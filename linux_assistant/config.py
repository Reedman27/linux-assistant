"""Central configuration shared by every stage of the pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --- Sources -----------------------------------------------------------------
# name -> list of URLs. Each source becomes data/raw/<name>.txt
SOURCES = {
    "gentoo": [
        "https://wiki.gentoo.org/wiki/Handbook:AMD64/Full/Installation",
        "https://wiki.gentoo.org/wiki/AMD64/CPU_Flags",
        "https://wiki.gentoo.org/wiki/Kernel/Configuration",
    ],
    "arch": ["https://wiki.archlinux.org/title/Installation_guide"],
    "alpine": ["https://wiki.alpinelinux.org/wiki/Installation"],
    "lfs": ["https://www.linuxfromscratch.org/lfs/view/stable/chapter01/introduction.html"],
    "crux": ["https://crux.nu/Main/Handbook3-7"],
    "slackware": ["https://docs.slackware.com/slackware:install"],
}

# Local, static documents that are always included (name -> path)
LOCAL_DOCS = {"gentoo_guide": ROOT / "data" / "base_guide.txt"}

# --- Paths -------------------------------------------------------------------
RAW_DIR = ROOT / "data" / "raw"
VECTOR_DB_DIR = ROOT / "gentoo_db"
COLLECTION_NAME = "linux_knowledge"
LORA_OUTPUT_DIR = ROOT / "linux_expert_model"
TRAIN_RESULTS_DIR = ROOT / "linux_ai_results"

# --- Harvesting --------------------------------------------------------------
REQUEST_TIMEOUT = 10
REQUEST_DELAY_SECONDS = 2  # be polite to the wikis
USER_AGENT = "linux-assistant/0.1 (personal docs harvester)"

# --- Chunking (kept small for 8GB RAM machines) ------------------------------
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 100

# --- Models ------------------------------------------------------------------
OLLAMA_MODEL = "phi3:mini"
BASE_MODEL = "TinyLlama/TinyLlama-1.1B-intermediate-step-1431k-3T"
MAX_TRAIN_TOKENS = 256
RAG_RESULTS = 3  # TinyLlama only has a 2048-token window, so fewer chunks than before
