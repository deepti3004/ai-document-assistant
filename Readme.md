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