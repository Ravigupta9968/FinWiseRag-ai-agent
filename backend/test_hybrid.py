from types import SimpleNamespace

from hybrid import bm25_search, reciprocal_rank_fusion


def doc(text, page):
    return SimpleNamespace(page_content=text, metadata={"source": "a.pdf", "page": page})


DOCS = [
    doc("Large language models predict the next word", 1),
    doc("Invoice INV-4471 total amount is 900", 2),
    doc("Neural networks learn patterns from data", 3),
]


def test_bm25_finds_exact_term():
    assert bm25_search("INV-4471", DOCS)[0].metadata["page"] == 2


def test_bm25_returns_nothing_without_matching_words():
    assert bm25_search("weather forecast", DOCS) == []


def test_fusion_prefers_doc_found_by_both():
    a, b, c = DOCS
    merged = reciprocal_rank_fusion([[a, b], [c, b]])
    assert merged[0] is b
    assert len(merged) == 3