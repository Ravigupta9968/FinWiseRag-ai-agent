from types import SimpleNamespace as N

from suggest import make_suggestions, parse_questions


def test_parses_clean_and_fenced_json():
    assert parse_questions('["a?", "b?"]') == ["a?", "b?"]
    assert parse_questions('```json\n["a?", 3, " b? "]\n```') == ["a?", "b?"]


def test_bad_output_gives_empty_list():
    assert parse_questions("no list here") == []
    assert parse_questions("[not json]") == []
    assert parse_questions(None) == []


def test_keeps_at_most_four():
    assert len(parse_questions('["1","2","3","4","5"]')) == 4


def test_model_failure_gives_empty_list():
    class Broken:
        chat = N(completions=N(create=lambda **k: 1 / 0))
    assert make_suggestions(Broken, "m", [N(page_content="x")]) == []