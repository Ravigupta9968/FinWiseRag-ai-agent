import numpy as np

from embeddings import LightEmbeddings


class FakeModel:
    def embed(self, texts, batch_size=256):
        for t in texts:
            yield np.array([float(len(t)), 1.0], dtype="float32")


def test_documents_and_query_give_plain_float_lists():
    emb = LightEmbeddings(model=FakeModel())
    docs = emb.embed_documents(["ab", "abcd"])
    assert docs == [[2.0, 1.0], [4.0, 1.0]]
    assert emb.embed_query("abc") == [3.0, 1.0]
    assert isinstance(docs[0][0], float)