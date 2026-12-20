import json

from formatting import format_sources

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_documents",
            "description": "Search the user's uploaded documents. Use for any question about their content.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Short English search query"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current events or facts not found in the documents.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Short English search query"}},
                "required": ["query"],
            },
        },
    },
]

MAX_ROUNDS = 3


def _ask(client, model, messages, tool_choice):
    return client.chat.completions.create(
        model=model, messages=messages, tools=TOOLS, tool_choice=tool_choice, temperature=0
    ).choices[0].message


def run_agent(client, model, system_prompt, user_message, doc_search, web_search,
              history=None, question=None):
    """Search the documents first (done by our code), then let the model use tools.
    Returns (answer, source_markdown)."""
    tools_impl = {"search_documents": doc_search, "web_search": web_search}
    messages = (
        [{"role": "system", "content": system_prompt}]
        + (history or [])
        + [{"role": "user", "content": user_message}]
    )
    doc_ctx, web_ctx = "", ""

    if question:
        print(f"AGENT TOOL: search_documents({question!r}) [automatic first step]")
        first = doc_search(question) or "No results found."
        doc_ctx += "\n\n" + first
        messages += [
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "first_search", "type": "function",
                 "function": {"name": "search_documents", "arguments": json.dumps({"query": question})}}]},
            {"role": "tool", "tool_call_id": "first_search", "content": first},
        ]

    for round_no in range(MAX_ROUNDS + 1):
        reply = _ask(client, model, messages, "none" if round_no == MAX_ROUNDS else "auto")

        if not reply.tool_calls:
            answer = reply.content or ""
            break

        messages.append({
            "role": "assistant",
            "content": reply.content,
            "tool_calls": [
                {"id": c.id, "type": "function",
                 "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in reply.tool_calls
            ],
        })
        for call in reply.tool_calls:
            try:
                query = json.loads(call.function.arguments)["query"]
                print(f"AGENT TOOL: {call.function.name}({query!r})")
                result = tools_impl[call.function.name](query) or "No results found."
            except Exception as e:
                result = f"Tool error: {e}"
            if call.function.name == "search_documents":
                doc_ctx += "\n\n" + result
            else:
                web_ctx += "\n\n" + result
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    sources = []
    if doc_ctx and "Page" in answer:
        sources.append(format_sources(doc_ctx.strip(), "document", answer))
    if web_ctx and "web search results" in answer.lower():
        sources.append(format_sources(web_ctx.strip(), "web", answer))
    return answer, "\n".join(s for s in sources if s)