# AI Research & Document Intelligence Assistant

An AI-powered document assistant that lets users upload PDF files,
search their contents, and ask questions in natural language. The
application uses Retrieval-Augmented Generation (RAG) to retrieve
relevant information from uploaded documents and generate context-aware
answers using Google's Gemini API.

## Live Application

-   **Frontend:** https://ai-document-assistant-2-c2jk.onrender.com/
-   **Backend API:** https://ai-document-assistant-e98a.onrender.com/
-   **Swagger documentation:**
    https://ai-document-assistant-e98a.onrender.com/docs

## Features

-   Upload, process, list, and delete PDF documents.
-   Extract text from PDFs and split it into overlapping chunks.
-   Generate embeddings using Google's Gemini embedding model.
-   Store and search document embeddings using FAISS.
-   Ask natural-language questions about uploaded documents.
-   Retrieve relevant document chunks before generating answers (RAG).
-   Return source references with generated answers.
-   Maintain conversation history using SQLite and SQLAlchemy.
-   Support follow-up questions using conversation context.
-   Detect duplicate uploads using SHA-256 file hashing.
-   Validate uploaded files and handle common upload errors.
-   Expose backend endpoints through FastAPI and Swagger UI.

## Technology Stack

  Area               Technologies
  ------------------ ---------------------------------------------------
  Frontend           React, JavaScript, HTML, CSS
  Backend            Python, FastAPI
  Embeddings         Google Gemini Embeddings (`gemini-embedding-001`)
  LLM                Google Gemini API
  Vector search      FAISS (`IndexFlatL2`)
  PDF processing     pypdf
  Database           SQLite, SQLAlchemy
  Validation         Pydantic
  Deployment         Render
  Containerization   Docker
  Version control    Git, GitHub

## Architecture

``` text
                         USER
                           |
                           v
                     React Frontend
                           |
                           v
                      FastAPI API
                           |
             +-------------+-------------+
             |                           |
             v                           v
        PDF Upload                  Ask a Question
             |                           |
             v                           v
       Extract PDF Text             Embed the Query
             |                           |
             v                           v
        Split into Chunks            Search FAISS
             |                           |
             v                           v
     Generate Embeddings          Retrieve Relevant
             |                    Document Chunks
             v                           |
        FAISS Index                      |
             |                           v
             +--------------------> Gemini API
                                         |
                                         v
                                  Answer + Sources
                                         |
                                         v
                                   React Frontend
```

## How the RAG Pipeline Works

The application has two main workflows.

### 1. Document ingestion

1.  A user uploads a PDF.
2.  The backend validates the file and extracts its text.
3.  The extracted text is split into smaller, overlapping chunks.
4.  Gemini generates an embedding for each chunk.
5.  The embeddings are added to the FAISS index.
6.  Chunk text and metadata are stored separately so retrieved vectors
    can be mapped back to their source content.

### 2. Question answering

1.  The user submits a question.
2.  The backend generates an embedding for the question.
3.  FAISS searches for the most similar document chunks.
4.  The backend retrieves the corresponding text and metadata.
5.  The retrieved context and conversation history are sent to Gemini.
6.  Gemini generates a context-aware answer.
7.  The backend returns the answer and source references.

The application uses `RETRIEVAL_DOCUMENT` for document embeddings and
`RETRIEVAL_QUERY` for question embeddings.

## Key Technical Decisions

### Embeddings

Embeddings represent text as numerical vectors. They allow the
application to find semantically relevant content even when the wording
of a question differs from the wording in a document.

The current implementation uses:

-   **Model:** `gemini-embedding-001`
-   **Vector dimensions:** 768

The project previously used Sentence Transformers with
`all-MiniLM-L6-v2` (384 dimensions), but migrated to Gemini Embeddings
to reduce the memory requirements of the deployed backend.

### FAISS

FAISS (Facebook AI Similarity Search) stores and searches vector
embeddings.

The project uses `IndexFlatL2`, which performs an exact
nearest-neighbour search using squared Euclidean distance. A smaller
distance indicates a closer vector match. The index is exact rather than
approximate.

### FAISS and chunk metadata

The application maintains two related storage files:

-   **`faiss.index`:** Stores numerical embeddings and supports
    similarity search.
-   **`chunks.pkl`:** Stores chunk text and metadata, such as document
    names and page numbers.

FAISS identifies the matching vector positions; the chunk metadata maps
those positions back to the original text and its source.

These files must remain synchronized.

### Chunking

PDF text is divided into smaller chunks so retrieval can focus on
relevant sections instead of processing an entire document for every
question.

The configured chunking parameters are:

-   **Chunk size:** 1000 characters
-   **Chunk overlap:** 200 characters

Overlap helps preserve context across chunk boundaries.

### Conversation history

SQLite and SQLAlchemy store conversations and messages. The API can use
a conversation ID to retrieve earlier messages, allowing the assistant
to handle follow-up questions with conversation context.

### Duplicate detection and validation

The upload workflow uses SHA-256 hashing to identify identical file
contents, even when filenames differ.

The application also validates uploaded PDFs and handles cases such as
empty files, files exceeding the configured 10 MB limit, corrupted PDFs,
duplicate uploads, and failed processing.

## Project Structure

``` text
ai-document-assistant/
│
├── app/
│   ├── main.py
│   ├── routes/
│   │   ├── document_routes.py
│   │   ├── search_routes.py
│   │   ├── ask_routes.py
│   │   └── conversation_routes.py
│   ├── services/
│   │   ├── pdf_service.py
│   │   ├── embedding_service.py
│   │   ├── vector_store.py
│   │   ├── document_service.py
│   │   └── llm_service.py
│   └── database/
│       ├── connection.py
│       └── models.py
│
├── frontend/
│   └── ...
│
├── uploads/
├── storage/
├── rebuild_embeddings.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
└── README.md
```

## Running Locally

### Prerequisites

-   Python 3.12
-   Node.js and npm
-   A Google Gemini API key
-   Git

### 1. Clone the repository

``` bash
git clone https://github.com/deepti3004/ai-document-assistant.git
cd ai-document-assistant
```

### 2. Set up the backend

Create and activate a virtual environment.

``` bash
python -m venv venv
```

On Windows PowerShell:

``` powershell
.\venv\Scripts\Activate.ps1
```

Install the Python dependencies:

``` bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

``` env
GEMINI_API_KEY=your_gemini_api_key
```

Start the backend from the **project root directory**:

``` bash
python -m uvicorn app.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

Swagger documentation:

`http://127.0.0.1:8000/docs`

### 3. Set up the frontend

Open a second terminal and move into the frontend directory:

``` bash
cd frontend
npm install
```

Create a `.env` file inside `frontend/`:

``` env
VITE_API_URL=http://127.0.0.1:8000
```

Start the frontend:

``` bash
npm run dev
```

Frontend:

`http://localhost:5173`

**Local development reminder:** Run the backend from the repository root
and the frontend from the `frontend` directory. The backend CORS
configuration must allow the local frontend origin.

## Running with Docker

Docker configuration is included for running the application in
containers.

From the project root:

``` bash
docker compose up --build
```

To stop the containers:

``` bash
docker compose down
```

Refer to the Docker configuration for the ports and environment
variables used by the local setup.

## API Overview

The backend exposes endpoints for document management, semantic search,
question answering, and conversation history.

  -------------------------------------------------------------------------------------
  Functionality                       Endpoint
  ----------------------------------- -------------------------------------------------
  Upload a PDF                        `POST /documents/upload`

  List documents                      `GET /documents/`

  Delete a document                   `DELETE /documents/{document_id}`

  Search document chunks              `POST /search`

  Ask a question using RAG            `POST /documents/ask`

  List conversations                  `GET /conversations/`

  Retrieve conversation messages      `GET /conversations/{conversation_id}/messages`
  -------------------------------------------------------------------------------------

For request schemas, parameters, and response examples, open the
[Swagger
documentation](https://ai-document-assistant-e98a.onrender.com/docs).

## Deployment

The project is deployed on Render:

-   **Frontend:** Render Static Site
-   **Backend:** Render Web Service running the Dockerized FastAPI
    application

The frontend uses the `VITE_API_URL` environment variable to identify
the backend API. The backend uses FastAPI CORS middleware to allow
requests from the deployed frontend origin.

## Deployment Considerations

The current deployment uses Render's free-tier services. Be aware that:

-   The backend may spin down after inactivity, so the first request can
    take longer.
-   The free service filesystem is ephemeral. Files stored locally,
    including uploaded PDFs, FAISS index data, and SQLite data, may not
    survive restarts or redeployments.
-   Reliable long-term storage requires persistent disk or external
    storage and database services.
-   Gemini API usage is subject to model availability, quotas, and rate
    limits.

## Future Improvements

-   Add user authentication and document-level access control.
-   Use persistent cloud storage for uploaded documents.
-   Move conversation data to a managed database such as PostgreSQL.
-   Add background processing for large document uploads.
-   Support additional document formats.
-   Explore hybrid search and metadata filtering.
-   Add automated tests, monitoring, and structured logging.

## Documentation

For detailed explanations of the concepts and implementation decisions used in this project, see:

- [Technical Notes](docs/TECHNICAL_NOTES.md) – Detailed explanations of RAG, embeddings, FAISS, SQLAlchemy, database sessions, SHA-256 hashing, pagination, CORS, and more.

## Author

**Deepti Singh**

-   GitHub: [deepti3004](https://github.com/deepti3004)
-   Project repository:
    [ai-document-assistant](https://github.com/deepti3004/ai-document-assistant)
