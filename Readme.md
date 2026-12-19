# FinWiseRAG: Agentic Document Assistant

Upload PDFs and ask questions. An agent searches your documents first and uses web search only when the answer is not there. Answers include file and page citations.

## Features

- Hybrid retrieval: FAISS (meaning) + BM25 (keywords), merged with Reciprocal Rank Fusion
- Tool-calling agent (Groq, `openai/gpt-oss-20b`): always searches documents first, then decides on web search
- Page-level citations and a short source list in the UI
- Chat memory for follow-up questions
- Hinglish, English and Hindi replies in the user's script
- Two-column PDF layout handling
- Upload validation (type, size, file name)
- Per-browser session indexes: one user's files never mix with another's
- Rate limiting: 20 chats and 5 uploads per minute per IP
- Starter questions generated from each uploaded document

## Evaluation

Retrieval is measured with `backend/evaluate.py` (hit@3 and MRR over 12 questions per PDF).

| PDF | FAISS MRR | Hybrid MRR |
|---|---|---|
| 5-page AI primer (single column) | 0.96 | 1.00 |
| 9-page IRS Form W-8BEN instructions (two columns) | 0.92 | 0.90 |

Both reach hit@3 = 12/12. The test sets are small, so hybrid search helped on one PDF and did not on the other.

## Architecture

```
Upload -> parse (pdfplumber, page metadata) -> chunk -> embeddings -> FAISS
Question -> agent -> search_documents (FAISS + BM25) -> [web_search] -> answer + sources
```

## Run locally

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# create backend/.env with GROQ_API_KEY=...
uvicorn main:app --reload

cd ../frontend
npm install
# create frontend/.env with VITE_API_URL=http://127.0.0.1:8000
npm run dev
```

## Run with Docker

```bash
docker compose up --build
```

Open http://localhost:3000.

## Tests

```bash
cd backend
python -m pytest -q
```

## Known limitations

- Sessions are not real accounts: clearing browser storage starts a new session, and indexes are deleted after 24 hours
- No login
- Scanned (image-only) PDFs are not supported
- Web answers depend on search snippets, so live data such as weather is not available