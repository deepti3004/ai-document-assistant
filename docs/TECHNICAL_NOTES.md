# Technical Notes --- AI Research & Document Intelligence Assistant

This document records the technical concepts and implementation
decisions behind the AI Document Assistant. The main
[`README.md`](../README.md) provides a project overview and setup
instructions; this file goes deeper into how the components work.

> **Implementation note:** The project originally used Sentence
> Transformers (`all-MiniLM-L6-v2`) for embeddings. The deployed
> implementation was migrated to Google's `gemini-embedding-001` model
> with 768-dimensional vectors. The Sentence Transformers notes below
> describe the earlier implementation for learning purposes.

## 1. Retrieval-Augmented Generation (RAG)

Retrieval-Augmented Generation combines information retrieval with
language generation.

A language model may not know the contents of a user's private PDF. RAG
addresses this by retrieving relevant text from the uploaded documents
and passing that text to the language model as context.

The application has two main stages:

### Document ingestion

1.  Receive and validate a PDF.
2.  Extract text from the PDF.
3.  Split the extracted text into chunks.
4.  Generate an embedding for each chunk.
5.  Add the embeddings to the FAISS index.
6.  Store the chunk text and metadata so search results can be mapped
    back to their source.

### Question answering

1.  Receive the user's question.
2.  Generate an embedding for the question.
3.  Search the FAISS index for relevant vectors.
4.  Retrieve the corresponding text chunks and metadata.
5.  Send the question, retrieved context, and relevant conversation
    history to Gemini.
6.  Return the generated answer and source references.

The retrieved context helps ground the response in the uploaded
documents. Retrieval quality still matters: if the relevant information
is not retrieved, the generated answer may be incomplete.

## 2. Embeddings

An embedding is a numerical representation of text. Text with related
meaning can have vectors that are close to one another in vector space.

For example, a user might ask, "How is information divided across
servers?" while a PDF uses the term "database sharding." Semantic
retrieval can help connect these expressions even though their wording
differs.

### Current implementation: Gemini Embeddings

The current application uses Google's `gemini-embedding-001` model.

-   Model: `gemini-embedding-001`
-   Vector dimensions configured by the application: 768
-   Document task type: `RETRIEVAL_DOCUMENT`
-   Query task type: `RETRIEVAL_QUERY`

The task type distinguishes document content from a search query. The
application uses document embeddings when indexing chunks and query
embeddings when searching.

**Important:** The vector dimension used to create the FAISS index must
match the dimension of every embedding added to it. The project checks
the index dimension to avoid silently using incompatible vectors.

### Earlier implementation: Sentence Transformers

The first version used Sentence Transformers with the model
`all-MiniLM-L6-v2`.

-   Model: `all-MiniLM-L6-v2`
-   Dimensions: 384
-   Transformer layers: 6
-   Maximum sequence length: 256 tokens
-   Output: a numerical vector for each input text

An example from that implementation:

``` python
embeddings = model.encode(
    chunks,
    convert_to_numpy=True
)
```

#### What does `convert_to_numpy=True` mean?

It tells Sentence Transformers to return the embeddings as a NumPy array
instead of a PyTorch tensor.

Why is that useful?

-   NumPy arrays are convenient for numerical operations.
-   FAISS accepts NumPy arrays as input.
-   Arrays can be converted to the data type and shape expected by
    FAISS.

This parameter belongs to the earlier Sentence Transformers `encode()`
call. It is not a setting passed to the current Gemini embedding API.

The project migrated away from local Sentence Transformers because its
PyTorch-related dependencies increased memory usage in the deployment
environment.

## 3. FAISS --- Vector Search

FAISS stands for **Facebook AI Similarity Search**. It is a library for
efficient similarity search and clustering of dense vectors.

The application uses FAISS to:

1.  Create a vector index.
2.  Add document embeddings to the index.
3.  Search the index using a query embedding.
4.  Return the positions of the nearest matching vectors and their
    distances.

### What is `IndexFlatL2`?

The project uses:

``` python
index = faiss.IndexFlatL2(dimension)
```

`IndexFlatL2` performs an exact nearest-neighbour search using squared
Euclidean (L2) distance. It compares the query vector against the stored
vectors and returns the closest matches.

-   Smaller distance means the vectors are closer under this metric.
-   Larger distance means they are farther apart.
-   It is an exact search, not an approximate-neighbour search.

A lower L2 distance is not a universal guarantee that two pieces of text
have the same meaning. It is a measure of distance in the embedding
space produced by the selected model.

### Adding and searching vectors

Conceptually, the workflow is:

``` python
# Add document vectors to the index
index.add(document_embeddings)

# Search using a query vector
distances, indices = index.search(query_embedding, top_k)
```

The returned `indices` identify positions in the indexed vectors. The
application uses those positions to look up the matching chunk metadata.

## 4. FAISS Index and Pickle Metadata

The application keeps vector data and chunk information separately.

### `storage/faiss.index`

Stores numerical vectors and supports similarity searches.

-   Contains document embeddings.
-   Performs nearest-neighbour searches.
-   Returns matching vector positions and distances.

### `storage/chunks.pkl`

Stores the information associated with each vector.

Depending on the stored metadata, this includes:

-   Extracted chunk text.
-   PDF filename or document identifier.
-   Page number.
-   Other chunk metadata.

**Key distinction:** FAISS tells the application which vector positions
are relevant. The chunk metadata maps those positions back to the actual
text and its source.

The FAISS index and the metadata collection must stay synchronized. If
vectors are deleted, reordered, or rebuilt, the corresponding metadata
must be updated consistently.

Pickle files should only be loaded from trusted sources. Loading an
untrusted pickle file can execute malicious code.

## 5. PDF Processing and Text Chunking

### PDF extraction

The PDF service uses `pypdf` to read PDF pages and extract their text.
Keeping page-level information makes it possible to identify where a
retrieved chunk came from.

PDF extraction quality depends on the source file. Scanned PDFs may
require OCR because they may contain page images rather than selectable
text.

### Why chunk documents?

Sending an entire PDF to the language model for every question is
inefficient and can exceed context limits. Chunking divides the text
into smaller sections that can be indexed and retrieved independently.

The configured chunking values are:

-   Chunk size: 1000 characters.
-   Chunk overlap: 200 characters.

Overlap preserves some text from the end of one chunk at the beginning
of the next. This helps avoid losing context when an important sentence
or idea crosses a chunk boundary.

The exact chunking implementation should be treated as the source of
truth if these settings change.

## 6. `document_service.py` and Separation of Responsibilities

`document_service.py` coordinates the document-processing components.

  Component                Responsibility
  ------------------------ ---------------------------------------------
  `pdf_service.py`         Extract text from PDF pages
  `text_chunker.py`        Split extracted text into chunks
  `embedding_service.py`   Generate numerical embeddings
  `vector_store.py`        Store and search vectors and their metadata

This separation keeps API route functions focused on HTTP request
handling and allows the processing logic to be reused and tested
independently.

A typical ingestion flow is:

``` text
PDF upload
   |
   v
PDF text extraction
   |
   v
Text chunking
   |
   v
Embedding generation
   |
   v
FAISS + chunk metadata storage
```

## 7. FastAPI and Pydantic Request Validation

FastAPI uses Pydantic models to validate request data.

For example:

``` python
from pydantic import BaseModel

class SearchRequest(BaseModel):
    query: str
    top_k: int = 3
```

When an endpoint declares a parameter using this model, FastAPI
automatically:

1.  Reads the JSON request body.
2.  Validates the data against `SearchRequest`.
3.  Creates a `SearchRequest` object.
4.  Passes that object to the endpoint function as `request`.

Pydantic validates that `top_k` is an integer. Additional application
logic can enforce business rules, such as requiring `top_k` to be
positive or below an application-defined maximum.

This distinction is useful:

-   **Type validation:** Is `top_k` an integer?
-   **Business validation:** Is the supplied integer allowed by the
    application?

## 8. SQL and SQLAlchemy

SQL is a language used to communicate with relational databases.
SQLAlchemy is a Python SQL toolkit and ORM that helps an application
work with relational databases using Python objects and expressions.

The project uses SQLite for conversation and message history.

### What is an engine?

An SQLAlchemy engine is the central object used to manage database
connectivity.

It knows:

-   Which database to connect to.
-   How to establish database connections.
-   How to execute SQL statements.
-   How to manage connection pooling where supported.

Creating an engine configures database connectivity; it does not mean
every request shares one database session.

### What is a database session?

A session is the object used by application code to interact with the
database and manage a unit of work.

For example:

``` python
db = SessionLocal()
```

`SessionLocal` is not itself a session. It is a session factory,
commonly created using `sessionmaker`. Calling it creates a new session.

### `flush()` vs `commit()`

-   `flush()` sends pending SQL statements to the database within the
    current transaction. It does not commit that transaction.
-   `commit()` commits the transaction, making its changes permanent.

A flush can be useful when the application needs a database-generated
identifier before the transaction is committed.

If an error occurs during a transaction, the application may need to
roll it back before continuing to use the session.

### What is `Base`?

In SQLAlchemy's declarative mapping style, `Base` is the base class used
to register ORM model definitions and their table metadata.

`Base.metadata.create_all()` creates tables that do not already exist.
It does **not** alter existing tables to add or change columns.

When an existing SQLite table needs a new column, the database schema
must be migrated separately. Do not delete the database just to add a
column if existing conversation history needs to be preserved.

## 9. FastAPI Database Dependency Injection

FastAPI can provide a database session to an endpoint using a dependency
such as `Depends(get_db)`.

A typical generator dependency follows this pattern:

``` python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

The request lifecycle is:

1.  The application creates the engine and configures database
    connectivity.
2.  The session factory is created.
3.  An incoming endpoint declares `db = Depends(get_db)`.
4.  FastAPI calls the dependency and creates a session.
5.  The endpoint performs database operations using that session.
6.  When the request finishes, the dependency's `finally` block closes
    the session.

Closing the session releases its database resources. It is separate from
committing a transaction.

## 10. Conversation History and Follow-up Questions

The application stores conversations and messages in SQLite using
SQLAlchemy.

A question-answering request can accept an optional `conversation_id`.

At a high level, the endpoint:

1.  Receives the question and optional conversation ID.
2.  Creates a conversation if a new one is needed.
3.  Saves the user's message.
4.  Retrieves previous messages for that conversation when applicable.
5.  Retrieves relevant PDF chunks through vector search.
6.  Sends the question, conversation history, and retrieved context to
    Gemini.
7.  Saves the assistant's response and source information.
8.  Returns the response and conversation identifier to the frontend.

Conversation history helps the assistant interpret follow-up questions.
For example, a user might ask "What are its advantages?" after asking
about database sharding. The earlier messages help resolve what "its"
refers to.

The application may rewrite a follow-up question into a standalone query
before retrieving document chunks. This is useful because vector
retrieval generally works better when the query contains the subject
explicitly.

### Why store sources as JSON?

An assistant response can have more than one source. Storing source
metadata as a JSON-compatible list allows a message to retain multiple
source objects, such as document names and page numbers.

The API can then return those sources to the frontend alongside the
answer.

## 11. Pagination: `limit` and `offset`

Conversation message endpoints use pagination to retrieve a manageable
number of records at a time.

-   `limit`: How many records to return.
-   `offset`: How many records to skip before returning results.

For example:

``` text
GET /conversations/1/messages?limit=20&offset=0
```

This requests the first 20 messages.

A later request could use:

``` text
GET /conversations/1/messages?limit=20&offset=20
```

This skips the first 20 messages and requests the next page.

Pagination avoids loading an entire long conversation in a single
request.

## 12. SHA-256 File Hashing and Duplicate Detection

The upload workflow uses SHA-256 hashing to identify duplicate PDF
contents.

How it works:

1.  Read the uploaded file's bytes.
2.  Pass the bytes to the SHA-256 hashing algorithm.
3.  Produce a 64-character hexadecimal digest.
4.  Store the digest with the document metadata.
5.  Calculate the digest for a new upload and compare it with existing
    records.

Identical byte contents produce the same SHA-256 digest, even if the
filenames differ.

This allows the application to reject duplicate content without relying
only on filenames.

A hash is a practical content fingerprint, not a mathematical proof that
two files are identical. The application uses it as a
duplicate-detection mechanism.

## 13. Upload Validation and Error Handling

The upload workflow validates files before or during processing and
returns appropriate HTTP errors for invalid requests.

  Condition                                   HTTP status
  ----------------------------------------- -------------
  Empty file                                          400
  File exceeds the configured 10 MB limit             413
  Corrupted or invalid PDF                            422
  Duplicate PDF                                       409

Failed processing should also clean up partially written files so
invalid uploads do not leave unnecessary files behind.

The exact response body and validation order are defined by the
implementation in the document upload route and service.

## 14. CORS --- Cross-Origin Resource Sharing

CORS is a browser security mechanism that controls whether a web page
from one origin can access resources from another origin.

During local development, the frontend and backend use different
origins:

-   React/Vite frontend: `http://localhost:5173`
-   FastAPI backend: `http://127.0.0.1:8000`

A browser may block frontend requests to the backend unless the backend
allows the frontend origin.

FastAPI provides `CORSMiddleware` to configure allowed origins, methods,
and headers.

The deployed frontend origin must also be included in the backend's
allowed origins:

``` text
https://ai-document-assistant-2-c2jk.onrender.com
```

An origin consists of the scheme, host, and port (if present). It does
not include a trailing path such as `/`.

## 15. Local Development Ports

The application is run in two separate terminals during local
development.

### Backend --- from the repository root

``` bash
python -m uvicorn app.main:app --reload
```

The local API is available at:

``` text
http://127.0.0.1:8000
```

Swagger documentation:

``` text
http://127.0.0.1:8000/docs
```

### Frontend --- from the `frontend` directory

``` bash
npm run dev
```

The Vite development server normally runs at:

``` text
http://localhost:5173
```

The frontend's `VITE_API_URL` environment variable points to the backend
API.

**Deployment note:** Render assigns the listening port to a web service
through its runtime environment. The local port `8000` is for local
development; it should not be assumed to be the port used by the
deployed Render backend.

## 16. Deployment and Storage Considerations

The frontend is deployed as a Render Static Site and the backend as a
Render Web Service using Docker.

The deployed frontend uses `VITE_API_URL` to call the backend. The
backend's CORS configuration permits the deployed frontend origin.

The current free-tier deployment has an important limitation: its local
filesystem is ephemeral. Uploaded PDFs, FAISS files, and SQLite data
stored on that filesystem may be lost when the service restarts or is
redeployed. Reliable long-term storage requires an appropriate
persistent disk or external object storage and a managed database.

The backend may also spin down after inactivity on a free service, so
the first request after a period of inactivity can take longer.

Gemini API requests are subject to model availability, rate limits, and
quotas.

## 17. Quick Concept Revision

  -----------------------------------------------------------------------
  Concept                             Purpose
  ----------------------------------- -----------------------------------
  Embedding                           Represents text as a numerical
                                      vector

  Gemini Embeddings                   Generates document and query
                                      vectors

  FAISS                               Searches vectors for nearest
                                      matches

  `IndexFlatL2`                       Exact nearest-neighbour search
                                      using squared L2 distance

  Pickle metadata                     Maps vector positions to text and
                                      document information

  Chunking                            Splits long text into smaller
                                      retrievable sections

  RAG                                 Retrieves relevant context before
                                      generating an answer

  Pydantic                            Validates request data

  SQLAlchemy Engine                   Manages database connectivity

  SQLAlchemy Session                  Performs database operations and
                                      manages a unit of work

  `flush()`                           Sends pending statements within the
                                      current transaction

  `commit()`                          Commits the transaction

  `Depends()`                         Injects dependencies into FastAPI
                                      endpoints

  `limit`                             Maximum number of records to return

  `offset`                            Number of records to skip

  SHA-256                             Generates a content hash for
                                      duplicate detection

  CORS                                Controls browser access across
                                      different origins
  -----------------------------------------------------------------------

------------------------------------------------------------------------

These notes describe the concepts behind the project. For exact
behavior, configuration, and current endpoint details, refer to the
implementation in the repository.
