import json
import re

PROMPT = (
    "Read these excerpts from a document. Write 4 short questions a reader might ask "
    "that the excerpts can answer. Use the document's language. Each question must be "
    "under 12 words. Reply with a JSON list of 4 strings and nothing else."
)


def parse_questions(text):
    match = re.search(r"\[.*\]", text or "", re.S)
    if not match:
        return []
    try:
        items = json.loads(match.group(0))
    except ValueError:
        return []
    return [q.strip() for q in items if isinstance(q, str) and q.strip()][:4]


def make_suggestions(client, model, chunks):
    """Ask the model for starter questions. Returns [] on any problem."""
    if not chunks:
        return []
    excerpts = "\n\n".join(c.page_content[:700] for c in chunks)
    try:
        reply = client.chat.completions.create(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": excerpts},
            ],
        )
        return parse_questions(reply.choices[0].message.content)
    except Exception as e:
        print(f"Suggestion Error: {e}")
        return []