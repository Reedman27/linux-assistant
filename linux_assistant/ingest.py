"""Stage 2a: build the ChromaDB vector index used for retrieval (RAG)."""
from langchain_text_splitters import RecursiveCharacterTextSplitter

from . import config
from .harvest import load_corpus


def get_collection(path=None, create=True):
    import chromadb  # lazy: only needed when a real DB is opened

    client = chromadb.PersistentClient(path=str(path or config.VECTOR_DB_DIR))
    if create:
        return client.get_or_create_collection(name=config.COLLECTION_NAME)
    return client.get_collection(name=config.COLLECTION_NAME)


def build_index(corpus: dict = None, collection=None) -> int:
    """Chunk every document and upsert into the collection.

    Uses upsert with deterministic ids, so re-running (e.g. the weekly refresh)
    updates chunks in place instead of failing on duplicate ids. Stale chunks from
    a source that shrank are removed.
    """
    corpus = corpus if corpus is not None else load_corpus()
    if not corpus:
        raise SystemExit("No documents found. Run `python -m linux_assistant harvest` first.")
    collection = collection or get_collection()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP
    )

    for name, text in corpus.items():
        chunks = splitter.split_text(text)
        if not chunks:
            continue
        ids = [f"{name}_{i}" for i in range(len(chunks))]
        collection.upsert(
            documents=chunks,
            ids=ids,
            metadatas=[{"source": name} for _ in chunks],
        )
        # drop leftovers from a previous, longer version of this source
        existing = collection.get(where={"source": name}, include=[])["ids"]
        stale = [i for i in existing if i not in set(ids)]
        if stale:
            collection.delete(ids=stale)
        print(f"  {name}: {len(chunks)} chunks")

    total = collection.count()
    print(f"Success! Knowledge base now contains {total} chunks.")
    return total
