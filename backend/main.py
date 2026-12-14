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

class QueryRequest(BaseModel):
    question: str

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
async def chat_with_pdf(request: QueryRequest):
    
    # CHECK the INDEX BEFORE ANY PROCESSING ---
    if not is_index_available():
        # Handle politely
        greeting_words = ["hello", "hi", "hey", "good morning", "thanks", "thank you", "ok", "bye"]
        if any(word in request.question.lower().strip() for word in greeting_words):
             return {"response": "Hello! I am FinRAG, ready to analyze your documents. Please upload a PDF file first to begin.", "source_context": ""}
        
        # Block all other queries
        return {
            "response": "I cannot answer your question yet. Please upload a PDF file to the sidebar first to build the document knowledge base.",
            "source_context": ""
        }
    
    # first, try to get context from the document
    search_query = to_english_query(request.question)
    context = get_answer_context(search_query)
    source_type = "document" 
    
    # If no context from document, try web search
    if not context:
        print("Context not found in PDF. Switching to Web Search...")
        web_results = search_web(search_query)
        if web_results:
            context = web_results
            source_type = "web"
        else:
            source_type = "none"

    current_date = datetime.now().strftime("%B %Y")

    user_message = f"""TODAY'S DATE: {current_date}
    SOURCE TYPE: {source_type.upper()}
    
    CONTEXT:
    {context}
    
    QUESTION: {request.question}"""
    
    chat_completion = client.chat.completions.create(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        model="openai/gpt-oss-20b",
        temperature=0,
    )
    
    response_text = chat_completion.choices[0].message.content

    # Prepare source context for response
    final_source = context
    if source_type == "web":
        final_source = "🌐 **Fetched from Web:**\n" + context
    elif source_type == "none" or "information not found" in response_text.lower():
        final_source = ""

    return {"response": response_text, "source_context": final_source}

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