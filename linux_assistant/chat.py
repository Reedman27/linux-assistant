"""Stage 3: one chat loop, two interchangeable model backends, optional RAG.

  --backend ollama   Phi-3 (or any Ollama model) served locally   [default]
  --backend lora     TinyLlama + the LoRA adapter you trained
  --no-rag           skip retrieval and ask the model directly
"""
from . import config

SYSTEM_PROMPT = (
    "You are a Linux expert specializing in Gentoo, Arch, Alpine, NixOS, Chimera, LFS, CRUX and "
    "Slackware, and in init systems and service managers (systemd, OpenRC, runit, s6, "
    "dinit, sysvinit and others). Give init-specific commands for the init the user asks about. "
    "Use the provided context to answer. If wiki context conflicts with the static guide, "
    "prefer the wiki, since it is more recent."
)


# --- Retrieval ---------------------------------------------------------------
def retrieve(collection, question: str, n: int = None) -> str:
    """Return the top-n relevant chunks joined into one context string."""
    n = n or config.RAG_RESULTS
    results = collection.query(query_texts=[question], n_results=n)
    docs = results["documents"][0]
    metas = (results.get("metadatas") or [[]])[0]
    parts = []
    for i, doc in enumerate(docs):
        source = metas[i].get("source", "?") if i < len(metas) and metas[i] else "?"
        parts.append(f"({source}) {doc}")
    return "\n".join(parts)


def build_prompt(question: str, context: str = "") -> str:
    if context:
        return (
            f"System: {SYSTEM_PROMPT}\n\nContext:\n{context}\n\n"
            f"User: {question}\nAI:"
        )
    return f"System: {SYSTEM_PROMPT}\nUser: {question}\nAI:"


# --- Backends ----------------------------------------------------------------
class OllamaBackend:
    def __init__(self, model: str = None):
        import ollama

        self.ollama = ollama
        self.model = model or config.OLLAMA_MODEL

    def stream(self, prompt: str):
        for chunk in self.ollama.generate(model=self.model, prompt=prompt, stream=True):
            yield chunk["response"]


class LoraBackend:
    def __init__(self, adapter_path=None):
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        adapter_path = adapter_path or config.LORA_OUTPUT_DIR
        print("Loading TinyLlama + LoRA adapter (CPU)...")
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(config.BASE_MODEL)
        model = AutoModelForCausalLM.from_pretrained(config.BASE_MODEL)
        self.model = PeftModel.from_pretrained(model, str(adapter_path)).to("cpu")

    def stream(self, prompt: str):
        from threading import Thread

        from transformers import TextIteratorStreamer

        # Keep room for the answer inside TinyLlama's 2048-token window.
        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1700)
        streamer = TextIteratorStreamer(
            self.tokenizer, skip_prompt=True, skip_special_tokens=True
        )
        kwargs = dict(
            **inputs,
            streamer=streamer,
            max_new_tokens=200,
            temperature=0.7,
            do_sample=True,
            pad_token_id=self.tokenizer.eos_token_id,
        )

        def run():
            with self.torch.no_grad():
                self.model.generate(**kwargs)

        Thread(target=run, daemon=True).start()
        yield from streamer


def make_backend(name: str, **kwargs):
    if name == "ollama":
        return OllamaBackend(**kwargs)
    if name == "lora":
        return LoraBackend(**kwargs)
    raise ValueError(f"Unknown backend: {name}")


# --- Loop --------------------------------------------------------------------
def chat(backend_name: str = "ollama", use_rag: bool = True):
    collection = None
    if use_rag:
        try:
            from .ingest import get_collection

            collection = get_collection(create=False)
        except Exception:
            print(
                "\033[1;33m[No knowledge base found. Run `python -m linux_assistant ingest`. "
                "Continuing without RAG.]\033[0m"
            )

    backend = make_backend(backend_name)
    mode = f"{backend_name}{' + RAG' if collection else ''}"
    print(f"\n\033[1;34m[Linux Assistant loaded: {mode}]\033[0m")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            question = input("\033[1;32m➜ \033[0m").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in ("exit", "quit"):
            break
        if not question:
            continue

        context = retrieve(collection, question) if collection else ""
        prompt = build_prompt(question, context)

        print("\033[1;34mAssistant:\033[0m ", end="")
        try:
            for piece in backend.stream(prompt):
                print(piece, end="", flush=True)
        except KeyboardInterrupt:
            print("\n[interrupted]")
            continue
        except Exception as e:  # e.g. Ollama not running / model not pulled
            print(f"\n\033[1;31m[Backend error: {e}]\033[0m")
            if backend_name == "ollama":
                print(f"Is Ollama running (`ollama serve`) and is `{config.OLLAMA_MODEL}` pulled "
                      f"(`ollama pull {config.OLLAMA_MODEL}`)?")
        print("\n")
