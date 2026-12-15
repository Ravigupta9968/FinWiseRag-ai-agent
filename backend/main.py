from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv
import os
import time
from typing import List
import shutil
from datetime import datetime
from rag_engine import process_batch_pdfs, get_answer_context
import tempfile
from upload_utils import MAX_FILE_SIZE, validate_pdf
from prompts import SYSTEM_PROMPT
from formatting import format_sources, small_talk
from agent import run_agent
from prompts import AGENT_PROMPT, SYSTEM_PROMPT
from ddgs import DDGS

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

def is_index_available():
    """Checks if the FAISS index folder exists."""
    return os.path.exists("faiss_index")

@app.post("/upload")
def upload_documents(files: List[UploadFile] = File(...)):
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

        success, message = process_batch_pdfs(paths)

    if not success:
        raise HTTPException(status_code=500, detail=message)

    return {"message": message, "filenames": [os.path.basename(p) for p in paths]}

@app.post("/chat")
def chat_with_pdf(request: QueryRequest):
    # Greetings need no search or LLM call
    reply = small_talk(request.question)
    if reply:
        return {"response": reply, "source_context": ""}

    if not is_index_available():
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
            lambda q: get_answer_context(q, threshold=None),
            search_web,
            history=history,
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