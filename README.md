# DataSentinel

DataSentinel is an AI-assisted data entry audit platform designed to identify data issues, generate SQL to validate data, and automate report creation for analyst and engineering roles. It reduces manual labor through computer automation, including schema alignment, conversational query completion, and consistent automated reporting — to improve confidence in audited data output.

### What's implemented

- **User authentication** — register, login, JWT-secured sessions
- **Dataset upload** — CSV and Excel files with automatic schema extraction
- **Conversational queries** — ask questions in plain English; Groq (Llama 3.3 70B) generates SQL, runs it, and returns a plain-language summary
- **RAG context** — uploaded dataset schemas are embedded into ChromaDB to improve query accuracy
- **Chart visualisation** — Charts auto-generated from query results
- **Documentation ingestion** — upload `.txt`/`.md`/`.rst` data dictionaries into the RAG store

### Still to implement

- **Schema alignment automation** — detect and flag mismatches between uploaded datasets and expected schemas
- **Automated report creation** — scheduled or on-demand audit reports exportable as PDF/Excel
- **Consistency reporting** — cross-dataset validation and anomaly highlighting for accountable, repeatable audits

**Repo:** https://github.com/sakshi-agx17/SER594-Team12-DataSentinel

## Team

| Name | GitHub |
|------|--------|
| Sakshi Agarwal | sakshi-agx17 |
| Bhavisha Sondagar | bsondaga |
| Disha Kempegowda | dkempego |
| Roshani Shriniwas Rathi | rsrathi |

---

## Services & Cost

| Service | Purpose |
|---------|---------|
| PostgreSQL 15 | User and dataset metadata |
| ChromaDB 0.5.3 | Vector store for RAG |
| Embeddings (local) | Default sentence-transformer via ChromaDB |
| Groq (Llama 3.3 70B) | Generates SQL from natural language queries |

> You need a **Groq API key** (free) from https://console.groq.com to use the `/datasets/query` endpoint. All other features work without it.

---

## Quick Start

**Prerequisites:** Docker Desktop, Git, Node.js 18+

### 1. Clone and configure

```bash
git clone https://github.com/sakshi-agx17/SER594-Team12-DataSentinel.git
cd SER594-Team12-DataSentinel
cp .env.example .env
```

Edit `.env` — required values:

```
JWT_SECRET=<run: python -c "import secrets; print(secrets.token_hex(32))">
GROQ_API_KEY=<your free key from console.groq.com>
```

> If you edit `.env` after the containers are already running, restart the backend to apply changes:
> ```bash
> docker-compose restart backend
> ```

### 2. Start the backend (Docker)

```bash
docker-compose up --build
```

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ChromaDB | http://localhost:8001 |

### 3. Start the frontend (local)

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at **http://localhost:5173**

---

## Demo Account

Use these credentials to log in at **http://localhost:5173**:

| Field | Value |
|-------|-------|
| Email | `test@example.com` |
| Password | `Test1234!` |

---

## API Usage

All endpoints except `/auth/signup`, `/auth/login`, and `/health` require a `Bearer` token.

### Register

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"mypassword","user_type":"normal"}'
```

### Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"mypassword"}'
```

Save the `access_token` from the response and use it as `Bearer <token>` below.

### Upload a Dataset

```bash
curl -X POST http://localhost:8000/datasets/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@your_data.csv"
```

Returns the dataset `id` and inferred schema. Schema is embedded into ChromaDB automatically.

### Query in Natural Language *(requires Groq API key — free)*

```bash
curl -X POST http://localhost:8000/datasets/query \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"dataset_id": 1, "question": "What are the top 5 products by revenue?"}'
```

Returns: SQL query + plain-language summary + result rows.

### Upload Documentation into RAG

```bash
curl -X POST http://localhost:8000/docs/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@data_dictionary.md"
```

Supported: `.txt`, `.md`, `.rst` (max 5 MB). Chunks are embedded into ChromaDB for query context.

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | ✅ | — | PostgreSQL connection string |
| `JWT_SECRET` | ✅ | — | Secret for signing JWTs |
| `GROQ_API_KEY` | ⚠️ needed for queries | — | Free key from console.groq.com — needed for `/datasets/query` |
| `GROQ_MODEL` | ❌ | `llama-3.3-70b-versatile` | Groq model to use |
| `CHROMA_HOST` | ❌ | *(empty)* | ChromaDB host — blank = embedded mode |
| `CHROMA_PORT` | ❌ | `8000` | ChromaDB port (Docker internal port) |
| `CHROMA_DB_DIR` | ❌ | `/data/chroma` | Embedded ChromaDB storage path |
| `UPLOAD_DIR` | ❌ | `/data/uploads` | Uploaded file storage path |
| `FRONTEND_URL` | ❌ | `http://localhost:3000` | CORS allowed origin |

---

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── core/          # config, JWT middleware, security helpers
│   │   ├── models/        # SQLAlchemy models (User, Dataset)
│   │   ├── routers/       # auth, datasets, docs API endpoints
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── services/      # ingestion, RAG, LLM, SQL execution, ChromaDB
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/              # React + Vite (register, login, upload, query pages)
├── docs/
├── docker-compose.yml
└── .env.example
```
