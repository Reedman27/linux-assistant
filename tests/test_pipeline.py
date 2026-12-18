from linux_assistant import chat, ingest, train


class FakeCollection:
    def __init__(self):
        self.store = {}

    def upsert(self, documents, ids, metadatas):
        for d, i, m in zip(documents, ids, metadatas):
            self.store[i] = (d, m)

    def get(self, where, include):
        return {"ids": [i for i, (_, m) in self.store.items() if m["source"] == where["source"]]}

    def delete(self, ids):
        for i in ids:
            self.store.pop(i, None)

    def count(self):
        return len(self.store)

    def query(self, query_texts, n_results):
        items = list(self.store.values())[:n_results]
        return {"documents": [[d for d, _ in items]], "metadatas": [[m for _, m in items]]}


def test_build_index_is_idempotent_and_removes_stale_chunks():
    col = FakeCollection()
    long_doc = "\n".join(f"Paragraph number {i} " + "x" * 300 for i in range(20))
    ingest.build_index({"gentoo": long_doc}, col)
    first = col.count()
    assert first > 1

    ingest.build_index({"gentoo": long_doc}, col)  # re-run: no duplicates, no error
    assert col.count() == first

    ingest.build_index({"gentoo": "short now, but long enough to be a real chunk of text"}, col)
    assert col.count() == 1  # stale chunks cleaned up


def test_build_training_texts_tags_source_and_drops_fragments():
    corpus = {"arch": "Menu\nRun pacstrap to install the base system onto the new root partition."}
    texts = train.build_training_texts(corpus)
    assert texts == ["[arch] Run pacstrap to install the base system onto the new root partition."]


def test_retrieve_labels_sources():
    col = FakeCollection()
    col.upsert(["use emerge --sync"], ["a"], [{"source": "gentoo"}])
    assert chat.retrieve(col, "sync?") == "(gentoo) use emerge --sync"


def test_build_prompt_with_and_without_context():
    with_ctx = chat.build_prompt("How?", "(gentoo) stuff")
    assert "Context:\n(gentoo) stuff" in with_ctx and with_ctx.endswith("AI:")
    assert "Context:" not in chat.build_prompt("How?")


def test_build_index_batches_large_sources():
    from linux_assistant.ingest import build_index

    class Client:
        def get_max_batch_size(self):
            return 3

    class Coll:
        _client = Client()

        def __init__(self):
            self.rows, self.calls = {}, []

        def upsert(self, documents, ids, metadatas):
            assert len(ids) <= 3
            self.calls.append(len(ids))
            for i, d, m in zip(ids, documents, metadatas, strict=True):
                self.rows[i] = (d, m)

        def get(self, where, include):
            return {"ids": [i for i, (_, m) in self.rows.items() if m == where]}

        def delete(self, ids):
            for i in ids:
                self.rows.pop(i)

        def count(self):
            return len(self.rows)

    coll = Coll()
    text = "\n\n".join(f"paragraph {n} " + "x" * 900 for n in range(8))
    assert build_index({"big": text}, coll) == 8
    assert len(coll.calls) > 1
