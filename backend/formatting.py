import re

REPLIES = {
    "hi": "Hello! How can I help you with your documents?",
    "hello": "Hello! How can I help you with your documents?",
    "hey": "Hello! How can I help you with your documents?",
    "how are you": "I'm doing well, thank you! How can I help you?",
    "kaise ho": "Main badhiya hoon! Aapko document mein kya jaanna hai?",
    "kese ho": "Main badhiya hoon! Aapko document mein kya jaanna hai?",
    "thanks": "You're welcome!",
    "thank you": "You're welcome!",
}


def small_talk(question):
    """Return a ready reply for greetings, otherwise None."""
    return REPLIES.get(question.lower().strip(" ?!.,"))


def format_sources(context, source_type, answer):
    """Turn the raw context into a short markdown source list."""
    if "information not found" in answer.lower():
        return ""

    if source_type == "web":
        links = re.findall(r"^Source: (.+)\nSnippet: .*\nLink: (\S+)", context, re.M)
        return "\n".join(f"- [{title}]({url})" for title, url in links)

    if source_type != "document":
        return ""

    parts = re.split(r"\[File: (.+?) \| Page: (\d+)\]\n", context)
    pages = {}
    for name, page, text in zip(parts[1::3], parts[2::3], parts[3::3]):
        pages.setdefault((name, page), " ".join(text.split()))

    cited = set(re.findall(r"Page\W*(\d+)", answer))
    keys = [k for k in pages if k[1] in cited] or list(pages)[:3]
    lines = []
    for name, page in keys:
        text = pages[(name, page)]
        snippet = text if len(text) <= 1500 else text[:1500] + "..."
        lines.append(f"- **{name}, Page {page}**: {snippet}")
    return "\n".join(lines)