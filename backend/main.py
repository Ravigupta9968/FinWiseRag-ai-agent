from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv
import os
import time
from typing import List
from datetime import datetime
from rag_engine import process_batch_pdfs, get_answer_context
import tempfile
from upload_utils import MAX_FILE_SIZE, validate_pdf
from prompts import SYSTEM_PROMPT
from formatting import format_sources, small_talk
from agent import run_agent
from prompts import AGENT_PROMPT, SYSTEM_PROMPT
from ddgs import DDGS
from ratelimit import RateLimiter
from sessions import cleanup_old, index_dir
from rag_engine import process_batch_pdfs, get_answer_context, sample_chunks
from suggest import make_suggestions

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

load_dotenv() 

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    print("ERROR: GROQ_API_KEY not found!")
client = Groq(api_key=GROQ_API_KEY)

class ChatMessage(BaseModel):
    role: str
    content: str


class QueryRequest(BaseModel):
    question: str
    history: List[ChatMessage] = []

chat_limit = RateLimiter(limit=20)
upload_limit = RateLimiter(limit=5)


def get_session(x_session_id: str = Header(None)):
    try:
        return index_dir(x_session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Missing or invalid session id.")


def limit(limiter):
    def check(request: Request):
        forwarded = request.headers.get("x-forwarded-for")
        ip = forwarded.split(",")[0].strip() if forwarded else request.client.host
        if not limiter.allow(ip):
            raise HTTPException(status_code=429, detail="Too many requests. Please wait a minute and try again.")
    return check

@app.post("/upload", dependencies=[Depends(limit(upload_limit))])
def upload_documents(files: List[UploadFile] = File(...), session_dir: str = Depends(get_session)):
    cleanup_old()
    with tempfile.TemporaryDirectory() as temp_dir:
        paths = []
        for file in files:
            data = file.file.read(MAX_FILE_SIZE + 1)
            try:
                name = validate_pdf(file.filename, data)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

            path = os.path.join(temp_dir, name)
            if path in paths:
                raise HTTPException(status_code=400, detail=f"Duplicate file name: {name}")
            with open(path, "wb") as buffer:
                buffer.write(data)
            paths.append(path)

        success, message = process_batch_pdfs(paths, session_dir)

    if not success:
        raise HTTPException(status_code=500, detail=message)

    suggestions = make_suggestions(client, "openai/gpt-oss-20b", sample_chunks(session_dir, 6))
    return {"message": message, "filenames": [os.path.basename(p) for p in paths], "suggestions": suggestions}

@app.post("/chat", dependencies=[Depends(limit(chat_limit))])
def chat_with_pdf(request: QueryRequest, session_dir: str = Depends(get_session)):
    # Greetings need no search or LLM call
    reply = small_talk(request.question)
    if reply:
        return {"response": reply, "source_context": ""}

    if not os.path.exists(session_dir):
        return {
            "response": "Please upload a PDF file from the sidebar first.",
            "source_context": "",
        }

    reply_style = (
        "Hindi in Devanagari script."
        if any("\u0900" <= ch <= "\u097f" for ch in request.question)
        else "Latin letters only. Hinglish gets Hinglish, English gets English."
    )
    user_message = f"""TODAY'S DATE: {datetime.now().strftime("%B %Y")}

QUESTION: {request.question}

REPLY STYLE: {reply_style}"""

    history = [
        {"role": "assistant" if m.role == "ai" else "user", "content": m.content[:1500]}
        for m in request.history[-6:]
        if m.role in ("user", "ai")
    ]

    try:
        response_text, source_context = run_agent(
            client,
            "openai/gpt-oss-20b",
            AGENT_PROMPT,
            user_message,
            lambda q: get_answer_context(q, session_dir, threshold=None),
            search_web,
            history=history,
            question=request.question,
        )
    except Exception as e:
        print(f"Agent Error: {e}")
        return {"response": "Something went wrong. Please try again.", "source_context": ""}

    return {"response": response_text, "source_context": source_context}

def search_web(query):
    skip_words = ["hello", "hi", "hey", "thanks", "ok", "bye"]
    if query.lower().strip() in skip_words or len(query.strip()) < 3:
        return ""

    print(f"Searching Web for: {query}")
    for attempt in range(1, 4):
        try:
            results = DDGS().text(query, max_results=3)
            if results:
                blocks = []
                for r in results:
                    block = f"Source: {r['title']}\nSnippet: {r['body']}"
                    if r["href"].startswith("http"):
                        block += f"\nLink: {r['href']}"
                    blocks.append(block)
                return "\n\n".join(blocks)
        except Exception as e:
            print(f"Web Search Error (attempt {attempt}): {e}")
            time.sleep(attempt)
    return ""


def to_english_query(question):
    try:
        result = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            temperature=0,
            messages=[
                {"role": "system", "content": "Rewrite the user's message as a short English search query. If it is already English, return it unchanged. Reply with the query only."},
                {"role": "user", "content": question},
            ],
        )
        return result.choices[0].message.content.strip() or question
    except Exception as e:
        print(f"Query Rewrite Error: {e}")
        return question


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)