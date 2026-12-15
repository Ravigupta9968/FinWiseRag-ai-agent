import json
from types import SimpleNamespace as N

from agent import run_agent


def call(name, query, i=1):
    return N(id=f"c{i}", function=N(name=name, arguments=json.dumps({"query": query})))


class FakeClient:
    """Plays back scripted model messages."""
    def __init__(self, script, fail_forced=False):
        self.fail_forced = fail_forced
        self.script = iter(script)
        self.chat = N(completions=N(create=self.create))
        self.tool_choices = []

    def create(self, **kw):
        self.tool_choices.append(kw["tool_choice"])
        if self.fail_forced and isinstance(kw["tool_choice"], dict):
            raise ValueError("forced choice not supported")
        return N(choices=[N(message=next(self.script))])


DOC = "[File: a.pdf | Page: 5]\nLLM weaknesses text"
WEB = "Source: News\nSnippet: x\nLink: https://e.com"


def run(script):
    client = FakeClient(script)
    out = run_agent(client, "m", "sys", "q", lambda q: DOC, lambda q: WEB)
    return client, out


def test_document_answer():
    _, (answer, src) = run([N(content=None, tool_calls=[call("search_documents", "weakness")]),
                            N(content="Bias (a.pdf, Page 5)", tool_calls=None)])
    assert "Page 5" in src and "e.com" not in src


def test_web_answer():
    _, (answer, src) = run([N(content=None, tool_calls=[call("web_search", "news")]),
                            N(content="Based on web search results, x", tool_calls=None)])
    assert src == "- [News](https://e.com)"


def test_no_tool_for_plain_answer():
    _, (answer, src) = run([N(content="Hi!", tool_calls=None)])
    assert answer == "Hi!" and src == ""


def test_stops_looping_after_max_rounds():
    loop = [N(content=None, tool_calls=[call("web_search", "x")]) for _ in range(3)]
    client, (answer, _) = run(loop + [N(content="final", tool_calls=None)])
    assert answer == "final" and client.tool_choices[-1] == "none"

def test_documents_are_searched_first():
    client, _ = run([N(content="Hi!", tool_calls=None)])
    assert client.tool_choices[0]["function"]["name"] == "search_documents"


def test_falls_back_to_auto_if_forcing_fails():
    client = FakeClient([N(content="ok", tool_calls=None)], fail_forced=True)
    answer, _ = run_agent(client, "m", "sys", "q", lambda q: DOC, lambda q: WEB)
    assert answer == "ok" and client.tool_choices[-1] == "auto"    