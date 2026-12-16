import re

from rank_bm25 import BM25Okapi


def tokenize(text):
    return re.findall(r"\w+", text.lower())


def bm25_search(query, docs, k=8):
    """Keyword search: docs that share words with the query, best first."""
    if not docs:
        return []
    corpus = [tokenize(d.page_content) for d in docs]
    words = tokenize(query)
    scores = BM25Okapi(corpus).get_scores(words)
    matches = [i for i in range(len(docs)) if set(words) & set(corpus[i])]
    matches.sort(key=lambda i: scores[i], reverse=True)
    return [docs[i] for i in matches[:k]]


def reciprocal_rank_fusion(result_lists, k=8, c=60):
    """Merge ranked lists: a doc ranked high in more lists comes first."""
    scores, found = {}, {}
    for results in result_lists:
        for rank, doc in enumerate(results, start=1):
            key = (doc.metadata.get("source"), doc.metadata.get("page"), doc.page_content)
            scores[key] = scores.get(key, 0) + 1 / (c + rank)
            found[key] = doc
    best = sorted(scores, key=scores.get, reverse=True)[:k]
    return [found[key] for key in best]