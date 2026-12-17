python -m uvicorn app.main:app --reload

Swagger URL: http://127.0.0.1:8000/docs

- Step 1 – Embeddings: Convert text chunks into vectors.
- Step 2 – FAISS: Store and search vectors.
- Step 3 – Retrieval: Find relevant chunks for a question.
- Step 4 – Gemini API: Generate answers using retrieved context.
- Step 5 – RAG Endpoint: Connect everything through /ask.


- Sentence Transformers: Converts text into numerical embeddings.
- FAISS: Stores and searches those embeddings efficiently.

Model: all-MiniLM-L6-v2 | Dimensions: 384 | Layers: 6 | Max Sequence Length: 256 tokens | Output: Numerical vector


What does convert_to_numpy=True mean?

It tells the model to return the embeddings as a NumPy array rather than a PyTorch tensor.

Why is that useful?
- NumPy arrays are convenient for numerical operations.
- FAISS can directly work with NumPy arrays.
- They are useful for similarity calculations.

We'll use FAISS(Facebook AI Similarity Search) to perform similarity searches over large collections of vectors:
1. Create a vector index.
2. Add embeddings to it.
3. Search for the most similar chunks.

lesser euclidean distance more similar the vectors are
IndexFlatL2 performs an exact search by comparing against stored vectors. It does not use an approximate search algorithm.


document_service.py coordinates four existing components:
Component	            Responsibility
pdf_service.py	        Extract PDF text
text_chunker.py	        Split text
embedding_service.py	Generate vectors
vector_store.py	        Store vectors and chunks

This separation keeps your API routes clean.


FastAPI automatically:
1. Reads the JSON request body.
2. Validates it against SearchRequest.
3. Creates a SearchRequest object.
4. Passes that object to the function as request.


Note: Pydantic already validates that top_k is an integer. This condition adds our custom business validation.


FAISS – faiss.index
Stores numerical vectors
- Stores document embeddings.
- Performs similarity searches.
- Returns matching vector positions and distances.


Pickle – chunks.pkl
Stores document information
- Stores actual document text.
- Stores PDF filenames.
- Stores page numbers.
- Maintains the correspondence between vectors and chunks.


FAISS tells you which document chunk is relevant, while Pickle helps you retrieve the actual content of that chunk.

We'll implement it in small steps:
1. Generate a file hash.
2. Store the hash with document metadata.
3. Reject duplicate uploads.
4. Test the behavior.

Create a SHA-256 hashing function
How it works:
- Takes the PDF's bytes as input.
- SHA-256 generates a unique 64-character hexadecimal hash.
- Identical file contents produce the same hash, regardless of filename


- Empty files → 400
- Files over 10 MB → 413
- Corrupted PDFs → 422
- Failed uploads → automatic file cleanup
- Duplicate PDFs → 409