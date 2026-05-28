# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the Application

Always use `uv` instead of `pip` to manage packages and run Python in this project. Never use `pip install` — add dependencies via `uv add <package>` and install with `uv sync`.

```bash
# Install dependencies (from repo root)
uv sync

# Start the server (from repo root)
chmod +x run.sh
./run.sh
```

The server runs on `http://localhost:8000`. The `run.sh` script changes into `backend/` and starts uvicorn from there — all relative paths in the backend (e.g. `../docs`, `./chroma_db`) are relative to `backend/`.

The `.env` file should be placed in `backend/` (not the repo root), since `config.py` calls `load_dotenv()` from that working directory:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Architecture

This is a full-stack RAG (Retrieval-Augmented Generation) chatbot for querying course materials.

**Request flow:**
1. Frontend (`frontend/`) POSTs `{ query, session_id }` to `/api/query`
2. `app.py` delegates to `RAGSystem.query()`
3. `RAGSystem` fetches conversation history, then calls `AIGenerator.generate_response()` with the `search_course_content` tool
4. Claude decides whether to call the tool; if so, `VectorStore.search()` does a semantic similarity lookup in ChromaDB
5. Tool results are fed back to Claude in a second API call; the final answer + sources are returned

**Key design decisions:**
- Conversation history is injected into the **system prompt as plain text** (not as proper `messages` array entries). Only the current question goes in `messages`.
- Claude controls when to search — it calls the tool for course-specific questions and answers general questions directly (one search per query max).
- ChromaDB uses two collections: `course_catalog` (course-level metadata) and `course_content` (text chunks). Course title is the unique ID in `course_catalog`.
- Embeddings use `all-MiniLM-L6-v2` via `sentence-transformers`. ChromaDB persists to `backend/chroma_db/`.

**Course document format** (files in `docs/`):
```
Course Title: <title>
Course Link: <url>
Course Instructor: <name>

Lesson 1: <title>
Lesson Link: <url>
<content...>
```
Documents are loaded on startup via `app.py`'s `startup_event`; already-indexed courses are skipped by title.

**Model and config** (`backend/config.py`):
- Model: `claude-sonnet-4-20250514`
- Chunk size: 800 chars, overlap: 100 chars
- Max search results: 5, max conversation history: 2 exchanges
