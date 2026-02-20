# PDF Summarizer

A full-stack web application that lets users upload PDF documents (up to 50 MB / 100 pages) and receive AI-generated structured summaries. Supports PDFs with tables and images via IBM's [docling](https://github.com/DS4SD/docling) library.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────┐
│  Next.js UI  │────▶│  FastAPI API  │────▶│ SQLite  │
│  (port 3000) │◀────│  (port 8000)  │     │  (file) │
└─────────────┘     └──────┬───────┘     └─────────┘
                           │
                    ┌──────┴───────┐
                    │   docling    │
                    │  OpenAI API  │
                    └──────────────┘
```

- **Frontend**: Next.js 15 with TypeScript and Tailwind CSS
- **Backend**: FastAPI with SQLAlchemy and SQLite
- **PDF Parsing**: docling (handles text, tables, and images → Markdown)
- **Summarization**: OpenAI gpt-5-mini with structured JSON output
- **Image Extraction**: Vision model describes charts, diagrams, and photos extracted from PDFs
- **Package Management**: uv (backend)

## Features

- Drag-and-drop or click-to-select PDF upload
- Client and server-side file size validation (50 MB limit)
- Background PDF processing with real-time status polling
- Structured summaries: title, executive summary, key points, tables/figures, conclusions
- Last 5 documents shown in history

## Setup & Running

### Prerequisites

- Docker and Docker Compose
- An OpenAI API key

### Quick Start

1. **Clone the repository**

   ```bash
   git clone <repo-url>
   cd pdf-summarizer
   ```

2. **Configure environment**

   ```bash
   cp .env.example .env
   # Edit .env and add your OpenAI API key
   ```

3. **Start the application**

   ```bash
   docker compose up --build
   ```

4. **Open the app**

   Navigate to [http://localhost:3000](http://localhost:3000)

### Local Development (without Docker)

**Backend:**

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

## API Documentation

### `POST /api/upload`

Upload a PDF file for processing.

- **Content-Type**: `multipart/form-data`
- **Body**: `file` — PDF file (max 50 MB)
- **Response**: `{ "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890", "status": "processing" }`

```bash
curl -X POST http://localhost:8000/api/upload \
  -F "file=@document.pdf"
```

### `GET /api/documents`

List the 5 most recent documents.

- **Response**:
  ```json
  [
    {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "filename": "document.pdf",
      "upload_date": "2025-01-01T12:00:00",
      "status": "completed",
      "page_count": 12
    }
  ]
  ```

### `GET /api/documents/{id}`

Get full document details including the summary.

- **Response**:
  ```json
  {
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "filename": "document.pdf",
    "upload_date": "2025-01-01T12:00:00",
    "status": "completed",
    "page_count": 12,
    "summary": "{\"title\": \"...\", \"executive_summary\": \"...\", ...}"
  }
  ```

The `summary` field is a JSON string with the following structure:

| Field                | Type     | Description                              |
|----------------------|----------|------------------------------------------|
| `title`              | string   | Document title                           |
| `executive_summary`  | string   | 2-4 sentence overview                    |
| `key_points`         | string[] | Main takeaways                           |
| `tables_and_figures` | array    | `{description, context}` for each        |
| `conclusions`        | string   | Final conclusions                        |

**Status values**: `processing`, `completed`, `failed`

## Docker Usage

The project includes a `docker-compose.yml` that runs both services:

| Service    | Port | Description            |
|------------|------|------------------------|
| `backend`  | 8000 | FastAPI + docling       |
| `frontend` | 3000 | Next.js UI             |

```bash
# Build and start
docker compose up --build

# Stop
docker compose down

# View logs
docker compose logs -f backend
```

Uploaded PDFs and the SQLite database are persisted in `backend/data/` via a Docker volume mount.

## Project Structure

```
pdf-summarizer/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── app/
│       ├── main.py              # FastAPI app, CORS, lifespan
│       ├── models.py            # SQLAlchemy models
│       ├── database.py          # SQLite engine + session
│       ├── routers/
│       │   └── documents.py     # Upload, list, detail endpoints
│       └── services/
│           ├── parser.py        # docling PDF → Markdown
│           └── summarizer.py    # OpenAI structured summary
└── frontend/
    ├── Dockerfile
    ├── next.config.ts
    └── src/app/
        ├── layout.tsx
        ├── page.tsx             # Upload + history
        ├── documents/[id]/
        │   └── page.tsx         # Summary detail view
        └── components/
            ├── UploadForm.tsx
            ├── SummaryCard.tsx
            └── HistoryList.tsx
```
