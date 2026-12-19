import os

from langchain_community.vectorstores import FAISS
from hybrid import bm25_search, reciprocal_rank_fusion
from rag_engine import embedding_model

# (question, pages that contain the answer)
QUESTIONS = [
    ("What kind of data does AI learn from?", {1}),
    ("What is an artificial neural network?", {1}),
    ("What do hidden layers do?", {2}),
    ("How is machine learning different from traditional programming?", {2}),
    ("What is supervised learning?", {2}),
    ("What is clustering in unsupervised learning?", {3}),
    ("How does reinforcement learning use rewards and penalties?", {3}),
    ("What is linear regression used for?", {3}),
    ("What is a large language model?", {4}),
    ("How does the attention mechanism work?", {4}),
    ("What are the weaknesses of LLMs?", {5}),
    ("Can LLMs help with coding and translation?", {5}),
]


def first_hit(docs, pages):
    """Rank (1-based) of the first chunk from a correct page, or None."""
    for rank, doc in enumerate(docs, start=1):
        if doc.metadata.get("page") in pages:
            return rank
    return None


def main(k=3):
    db = FAISS.load_local(os.environ.get("INDEX_DIR", "faiss_index"), embedding_model, allow_dangerous_deserialization=True)
    chunks = list(db.docstore._dict.values())
    ranks = {"FAISS": [], "Hybrid": []}

    for question, pages in QUESTIONS:
        dense = [d for d, _ in db.similarity_search_with_score(question, k=20)]
        hybrid = reciprocal_rank_fusion([dense, bm25_search(question, chunks, k=20)])
        ranks["FAISS"].append(first_hit(dense[:k], pages))
        ranks["Hybrid"].append(first_hit(hybrid[:k], pages))
        print(f"FAISS={ranks['FAISS'][-1]}  Hybrid={ranks['Hybrid'][-1]}  {question}")

    for name, found in ranks.items():
        hits = sum(r is not None for r in found)
        mrr = sum(1 / r for r in found if r) / len(found)
        print(f"{name}: hit@{k} = {hits}/{len(found)}, MRR = {mrr:.2f}")


if __name__ == "__main__":
    main()