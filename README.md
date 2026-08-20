# InfoPilot 🚗

### AI Assistant for the Nova Solara EV Infotainment System

> Built with Flask · ChromaDB · Groq (Llama 3.3 70B) · React · Whisper
>
> Adapted from a legal-assistant project (NyayaFlow) — same RAG + Agent
> architecture, new domain: an in-car infotainment manual assistant that
> demonstrates **RAG**, an **AI Agent**, and (with the orchestrator module)
> **Agentic AI**, all in one working app.

---

## Why this exists

Built to demonstrate three related-but-distinct AI concepts using one real,
working system instead of three separate slides:

| Concept | Where it lives | What it does |
|---|---|---|
| **RAG** | `backend/rag.py` | Retrieves chunks from the Solara manual (ChromaDB) and answers using only that context. |
| **AI Agent** | `backend/agent.py` | Wraps RAG with a decision loop: judges if the manual actually answers the question; if not, it autonomously identifies a search topic, searches the live web, fetches/extracts a source, answers from it, and **permanently ingests it** so the same question hits the fast RAG path next time. |
| **Agentic AI** | `backend/orchestrator.py` | Chains multiple specialized agents (Manual agent, Climate agent, Trip agent) to fulfill one compound goal end-to-end, each step feeding the next. |

See `PRESENTATION_GUIDE.md` for a suggested talking-point script mapped to
each file.

---

## Project Structure

```
infopilot/
├── backend/
│   ├── app.py                # Flask server + API endpoints
│   ├── ingest.py             # PDF → chunks → embeddings → ChromaDB
│   ├── rag.py                # Pure RAG engine
│   ├── agent.py               # RAG + autonomous web-search fallback (the Agent)
│   ├── orchestrator.py        # Multi-agent chain (the Agentic AI demo)
│   ├── document_gen.py        # LLM drafting + ReportLab PDF (bug reports, etc.)
│   ├── whisper_utils.py       # OpenAI Whisper voice transcription
│   ├── requirements.txt
│   ├── .env.example
│   └── data/
│       ├── generate_manual.py # Regenerates the sample Solara manual PDFs
│       └── pdfs/               # ← The infotainment manual lives here
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── pages/
│   │   │   ├── ChatPage.jsx        # Manual Q&A chat (RAG + Agent)
│   │   │   └── DocBuilderPage.jsx  # Document wizard
│   │   └── components/
│   │       └── VoiceMicButton.jsx  # Mic → Whisper
│   └── package.json
├── PRESENTATION_GUIDE.md
└── README.md
```

---

## Quick Start

### 1. Backend Setup

```
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# → Edit .env and add your GROQ_API_KEY
#   Get one free at: https://console.groq.com
```

### 2. Generate & Ingest the Manual

The sample Nova Solara manual is generated as PDFs, then chunked and embedded:

```
cd backend/data
python generate_manual.py     # (re)creates the 6 manual PDFs in ./pdfs/
cd ..
python ingest.py               # chunk → embed → store in ChromaDB
```

You should see something like:

```
[ingest] Found 6 PDFs in ./data/pdfs
[ingest] Loading embedding model: BAAI/bge-small-en-v1.5
  → touchscreen_navigation.pdf: 2 pages → 9 chunks
  → bluetooth_media_pairing.pdf: 2 pages → 11 chunks
[ingest] ✓ Done. Collection 'infotainment_docs' now has ~55 vectors.
```

### 3. Start the Flask Server

```
python app.py
# → http://localhost:8000
```

Register a demo account (gets 100 free tokens, no payment needed):

```
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","name":"Demo","password":"demo123"}'
```

Copy the `access_token` from the response, then test the RAG/Agent chat:

```
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"query": "How do I pair my phone over Bluetooth?"}'
```

Try a question NOT in the manual to see the Agent kick in:

```
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"query": "Why wont Android Auto connect to my car?"}'
```

Response includes `"used_agent": true` and `"topic_fetched"` when it had to
go find the answer live on the web instead of using the manual.

### 4. Try the Agentic AI (multi-agent) Demo

```
curl -X POST http://localhost:8000/api/agentic-demo \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"goal": "Plan a 2 hour road trip and get the cabin ready for arrival"}'
```

Returns a step-by-step trace showing each sub-agent's reasoning and output —
this is the part of the demo that's clearly *not* just RAG or a single agent.

### 5. Start the React Frontend

```
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

---

## API Endpoints

### `POST /api/chat`
RAG + Agent Q&A over the Solara manual (falls back to live web search).

```
// Response
{
  "answer": "...",
  "sources": [{ "source": "bluetooth_media_pairing.pdf", "page": 1, "similarity": 0.87 }],
  "used_agent": false,
  "topic_fetched": null
}
```

### `POST /api/agentic-demo`
Runs the multi-agent orchestrator for a compound goal (see `orchestrator.py`).

### `POST /api/generate-doc`
Draft and download a PDF. Supported `doc_type` values:
- `bug_report`
- `feature_request`
- `service_ticket`
- `release_notes`

### `POST /api/transcribe`
Whisper voice transcription (multi-language).

---

## Tech Stack

| Layer          | Technology                                    |
| -------------- | --------------------------------------------- |
| LLM            | Groq API — Llama 3.3 70B                      |
| Embeddings     | BAAI/bge-small-en-v1.5 (SentenceTransformers) |
| Vector DB      | ChromaDB (persistent, cosine similarity)      |
| Chunking       | LangChain RecursiveCharacterTextSplitter      |
| Web search      | DuckDuckGo (no API key needed)                |
| Backend        | Flask 3 + Flask-CORS                          |
| PDF Generation | ReportLab                                     |
| Voice          | OpenAI Whisper (base model)                   |
| Frontend       | React 18 + Vite + Tailwind CSS                |

---

## Original Project

This is a re-skinned fork of **NyayaFlow**, a RAG-based legal assistant for
India — same underlying RAG/agent architecture, different domain and content.
