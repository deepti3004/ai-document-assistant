
import faiss
import numpy as np


class VectorStore:

    # Constructor: Initialize FAISS vector index and storage for original chunks.
    def __init__(self, dimension=384):

        # Creates an empty FAISS index using L2 (Euclidean) distance.
        # dimension=384 because MiniLM-L6-v2 generates 384-dimensional embeddings.
        self.index = faiss.IndexFlatL2(dimension)

        # Stores original text chunks along with their metadata.
        # FAISS stores only embeddings, so we maintain a separate list
        # to map FAISS indices to their corresponding text and metadata.
        self.chunks = []

    # Add embedding vectors and their corresponding text chunks to FAISS.
    def add_embeddings(self, embeddings, chunks):

        # Convert embeddings into a NumPy array of float32.
        # FAISS expects vectors in float32 format.
        embeddings = np.asarray(
            embeddings, dtype="float32"
        )

        # Validate that every embedding has a corresponding text chunk.
        # Both lists must have the same number of elements to maintain
        # the correct mapping between FAISS indices and original chunks.
        if len(embeddings) != len(chunks):
            raise ValueError(
                "Number of embeddings and chunks must match"
            )

        # Add embedding vectors to the FAISS index.
        # FAISS automatically assigns sequential indices to the vectors.
        self.index.add(embeddings)

        # Store the original chunks and their metadata separately.
        for chunk in chunks:

            # Backward compatibility:
            # If a plain string is provided instead of a dictionary,
            # convert it into a dictionary with default metadata values.
            if isinstance(chunk, str):
                chunk = {
                    "text": chunk,
                    "filename": None,
                    "page_number": None
                }

            # Append the chunk to our storage.
            # Its position in this list corresponds to its FAISS index.
            self.chunks.append(chunk)

    # Search the FAISS index for the most similar stored embeddings.
    def search(self, query_embedding, k=3):

        # If no chunks have been stored, return an empty list.
        # This prevents searching an empty FAISS index.
        if not self.chunks:
            return []

        # Convert the query embedding into a NumPy float32 array.
        # Square brackets add the batch dimension because FAISS
        # expects a 2D array: (number of vectors, vector dimensions).
        query_embedding = np.asarray(
            [query_embedding], dtype="float32"
        )

        # Ensure k does not exceed the number of stored chunks.
        # This prevents FAISS from requesting more results than available.
        k = min(k, len(self.chunks))

        # Perform similarity search.
        # distances: L2 distances between the query and nearest vectors.
        # indices: Positions of the nearest vectors in the FAISS index.
        distances, indices = self.index.search(
            query_embedding, k
        )

        # Initialize an empty list to store the final search results.
        results = []

        # Iterate through the returned FAISS indices.
        # enumerate() provides both the result position (i)
        # and the corresponding FAISS index.
        for i, index in enumerate(indices[0]):

            # Retrieve the original chunk using its FAISS index.
            # The same position is maintained in self.chunks.
            chunk = self.chunks[index]

            # Construct a result containing the original text,
            # source filename, page number, and similarity distance.
            results.append({
                "chunk": chunk["text"],
                "filename": chunk.get("filename"),
                "page_number": chunk.get("page_number"),
                "distance": float(distances[0][i])
            })

        # Return all retrieved chunks along with their metadata.
        return results
