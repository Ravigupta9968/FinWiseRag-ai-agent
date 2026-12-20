# FinWise: Agentic Document Assistant

[![CI](https://github.com/Ravigupta9968/FinWiseRag-ai-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Ravigupta9968/FinWiseRag-ai-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688)
![React](https://img.shields.io/badge/React-Vite-61dafb)
![License](https://img.shields.io/badge/license-MIT-green)

Upload PDFs and ask questions about them in English, Hindi or Hinglish. An AI agent searches your documents first, falls back to the web only when the answer is not in your files, and shows the **file and page** behind every answer.

**Live demo:** https://fin-wise-rag-ai-agent.vercel.app
(The backend runs on a free tier, so the first request after a pause can take about a minute.)

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/FinWiseRAG_start.png" alt="Upload a PDF and pick a starter question"></td>
    <td width="50%"><img src="docs/FinWiseRAG_answer.png" alt="Answer with file and page citations"></td>
  </tr>
  <tr>
    <td align="center"><sub>Upload a PDF and get starter questions</sub></td>
    <td align="center"><sub>Answers cite the file and page</sub></td>
  </tr>
</table>

## Features

**Retrieval**
- Hybrid search: FAISS (meaning) plus BM25 (exact keywords), merged with Reciprocal Rank Fusion
- Page-level metadata, so citations point to the real page
- Two-column PDF pages are read in the correct order
- Overview requests ("summarize this document") sample the whole document instead of one topic

**Agent**
- Tool-calling agent on Groq (`openai/gpt-oss-20b`) with two tools: `search_documents` and `web_search`
- The document search always runs first (enforced in code); the model then decides whether the web is needed
- Chat memory (last 6 messages) for follow-up questions
- Replies in the language and script of the question (English, Hindi in Devanagari, Hinglish in Roman letters)
- Four starter questions generated from each uploaded document

**Product and safety**
- Per-browser session indexes: one user's files never mix with another's, and are deleted after 24 hours
- Upload validation (PDF only, 15 MB, safe file names, PDF header check)
- Rate limiting: 20 chats and 5 uploads per minute per IP
- Responsive UI with light and dark themes, source chips and expandable snippets

## How it works

```mermaid
flowchart LR
    A[Upload PDFs] --> B[Validate and parse<br/>pdfplumber, page metadata]
    B --> C[Chunk and embed<br/>MiniLM]
    C --> D[(FAISS index<br/>per session)]
    Q[Question + chat history] --> G{Agent}
    G -->|always first| H[search_documents<br/>FAISS + BM25 + RRF]
    H --> D
    G -->|only if needed| W[web_search<br/>DuckDuckGo]
    H --> G
    W --> G
    G --> R[Answer with file and page citations]
```

1. **Ingestion:** each PDF page is extracted (column-aware), split into chunks that keep `source` and `page` metadata, embedded with `sentence-transformers/all-MiniLM-L6-v2`, and stored in a FAISS index inside the user's session folder.
2. **Retrieval:** the agent writes an English search query, and the tool returns the best chunks from dense search and BM25, merged by rank.
3. **Answering:** the model answers only from the tool results, cites `(file, Page N)`, and starts web answers with "Based on web search results". If the document does not contain the answer, it says so.

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn |
| LLM | Groq API (`openai/gpt-oss-20b`), tool calling |
| Retrieval | LangChain, FAISS, `rank-bm25`, sentence-transformers |
| PDF parsing | pdfplumber |
| Web search | `ddgs` (DuckDuckGo) |
| Frontend | React 19, Vite, react-markdown |
| DevOps | Docker, Docker Compose, GitHub Actions |
| Hosting | Render (backend), Vercel (frontend) |

## Project structure

```
.
├── backend/
│   ├── main.py            # API routes, session and rate-limit dependencies
│   ├── agent.py           # Tool-calling loop (document-first, max 3 rounds)
│   ├── rag_engine.py      # Indexing and retrieval
│   ├── hybrid.py          # BM25 search and rank fusion
│   ├── pdf_text.py        # Two-column page detection
│   ├── prompts.py         # Agent system prompt
│   ├── formatting.py      # Source list formatting
│   ├── suggest.py         # Starter question generation
│   ├── sessions.py        # Session folders and cleanup
│   ├── ratelimit.py       # In-memory rate limiter
│   ├── upload_utils.py    # Upload validation
│   ├── evaluate.py        # Retrieval evaluation (hit@3, MRR)
│   ├── test_*.py          # Unit tests
│   └── Dockerfile
├── frontend/
│   ├── src/App.jsx
│   ├── src/components/    # ChatInterface, FileUpload
│   └── Dockerfile
├── .github/workflows/ci.yml
└── docker-compose.yml
```

## API

All requests need an `X-Session-Id` header (a UUID the frontend creates and keeps in the browser).

| Method | Endpoint | Body | Returns |
|---|---|---|---|
| `POST` | `/upload` | `multipart/form-data`, field `files` (PDFs) | `message`, `filenames`, `suggestions` |
| `POST` | `/chat` | `{ "question": "...", "history": [{ "role": "user", "content": "..." }] }` | `response`, `source_context` |

Interactive docs: `http://localhost:8000/docs`

## Getting started

### Prerequisites
- Python 3.11 and Node.js 20
- A free [Groq API key](https://console.groq.com/keys)

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
echo GROQ_API_KEY=your_key_here > .env
uvicorn main:app --reload
```

### Frontend

```bash
cd frontend
npm install
echo VITE_API_URL=http://127.0.0.1:8000 > .env.development
npm run dev
```

Open http://localhost:5173.

### Docker

```bash
# put GROQ_API_KEY=... in backend/.env first
docker compose up --build
```

Open http://localhost:3000.

## Testing and evaluation

```bash
cd backend
python -m pytest -q            # 29 unit tests
```

GitHub Actions runs the backend tests and the frontend build on every push and pull request.

**Retrieval evaluation.** `backend/evaluate.py` checks whether the correct page appears in the top 3 results for 12 hand-written questions per PDF. Set `INDEX_DIR` to a session folder under `backend/indexes/` to run it.

| PDF | FAISS only (MRR) | Hybrid (MRR) |
|---|---|---|
| 5-page AI primer, single column | 0.96 | 1.00 |
| 9-page IRS Form W-8BEN instructions, two columns | 0.92 | 0.90 |

Both setups found the right page in the top 3 for all 12 questions on both PDFs (hit@3 = 12/12). The test sets are small, so hybrid search helped on one document and slightly hurt on the other. It should be re-measured on larger and more varied documents.

## Design decisions

- **Document first, enforced in code.** The model sometimes went straight to the web even though the prompt said otherwise, so the first tool call is forced to `search_documents`.
- **Agent routing instead of a score threshold.** A fixed similarity cutoff worked for English but sent Hinglish questions to the web. The agent now writes an English query and decides which tool to use.
- **Column-aware parsing.** Reading two-column pages line by line mixed paragraphs together. Pages are now detected and read left column first.
- **Isolation without accounts.** Each browser gets a random session ID and its own index folder. This keeps users separate without a login, which suits a public demo.

## Known limitations

- Sessions are not real accounts: clearing browser storage starts a new session, and indexes are deleted after 24 hours
- Scanned (image-only) PDFs are not supported, and complex tables are not parsed specially
- Web answers use search snippets, so live data such as weather is not available
- Rate limits are kept in memory and reset when the server restarts
- Only PDF files are supported

## Roadmap

- [ ] Streaming responses
- [ ] User accounts and a database for chat history
- [ ] DOCX, TXT and CSV uploads
- [ ] A larger evaluation set and answer-quality metrics (for example RAGAS)

## License

MIT. See [LICENSE](LICENSE).

## Author

**Ravi Gupta**. GitHub: [@Ravigupta9968](https://github.com/Ravigupta9968)
