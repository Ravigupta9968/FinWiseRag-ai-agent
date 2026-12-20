import os

from langchain_core.embeddings import Embeddings

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class LightEmbeddings(Embeddings):
    """MiniLM embeddings through ONNX (no PyTorch), so the app fits in 512 MB."""

    def __init__(self, model=None):
        if model is None:
            from fastembed import TextEmbedding

            model = TextEmbedding(
                model_name=MODEL_NAME, cache_dir=os.environ.get("EMBED_CACHE", "models")
            )
        self.model = model

    def embed_documents(self, texts):
        return [v.tolist() for v in self.model.embed(texts, batch_size=32)]

    def embed_query(self, text):
        return next(iter(self.model.embed([text]))).tolist()