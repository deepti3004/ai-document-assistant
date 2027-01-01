
# Import FAISS.
# FAISS is a library used to store and search vector embeddings efficiently.
import faiss

# Import NumPy.
# NumPy helps us work with numerical arrays and embeddings.
import numpy as np

# Import pickle.
# Pickle allows us to save Python objects (such as chunk metadata)
# into a file and load them later.
import pickle

# Import Path to handle file and folder paths.
# It is generally easier and safer than manually writing path strings.
from pathlib import Path


# Define the folder where we will store our FAISS index and metadata.
STORAGE_DIR = Path("storage")

# Define the path where the FAISS index will be saved.
INDEX_PATH = STORAGE_DIR / "faiss.index"

# Define the path where the document chunks and their metadata will be saved.
METADATA_PATH = STORAGE_DIR / "chunks.pkl"


# Create a class responsible for storing and searching embeddings.
class VectorStore:

    # Constructor: automatically runs whenever we create a VectorStore object.
    # dimension=768 means each embedding contains 768 numerical values.
    def __init__(self, dimension=768):

        # Create the storage folder if it doesn't already exist.
        # exist_ok=True prevents an error if the folder already exists.
        STORAGE_DIR.mkdir(exist_ok=True)

        # Check whether both the FAISS index and metadata files already exist.
        # We need both files to restore the previously stored documents.
        if INDEX_PATH.exists() and METADATA_PATH.exists():

            # Load the previously saved FAISS index from disk.
            self.index = faiss.read_index(str(INDEX_PATH))
            
            # Ensure the saved index matches the new embedding dimension
            if self.index.d != dimension:
                raise ValueError(
                    f"FAISS dimension mismatch: expected {dimension}, "
                    f"but found {self.index.d}. Rebuild the index."
                )

            # Open the metadata file in binary read mode ("rb").
            with open(METADATA_PATH, "rb") as file:

                # Deserialize the saved Python object using pickle.
                # This restores the previously stored document chunks and metadata.
                self.chunks = pickle.load(file)

        else:

            # Create a new FAISS index using IndexFlatL2.
            # IndexFlatL2 uses Euclidean (L2) distance to find similar vectors.
            # The dimension must match the size of our generated embeddings.
            self.index = faiss.IndexFlatL2(dimension)

            # Create an empty list to store document chunks and their metadata.
            self.chunks = []


    # Method to add new embeddings and their corresponding document chunks.
    def add_embeddings(self, embeddings, chunks):

        # Convert embeddings into a NumPy array of float32 values.
        # FAISS expects embeddings in this numerical format.
        embeddings = np.asarray(
            embeddings, dtype="float32"
        )

        # Check whether the number of embeddings matches the number of chunks.
        # Every embedding must have a corresponding document chunk.
        if len(embeddings) != len(chunks):

            # Raise an error if the counts do not match.
            raise ValueError(
                "Number of embeddings and chunks must match"
            )

        # Check two things:
        # 1. Embeddings must be a 2-dimensional array.
        # 2. Each embedding must have the same dimension as the FAISS index.
        if embeddings.ndim != 2 or embeddings.shape[1] != self.index.d:

            # Raise an error if the embedding structure or dimension is incorrect.
            raise ValueError("Embedding dimension mismatch")

        # Add the new embeddings to the FAISS index.
        self.index.add(embeddings)

        # Add the corresponding document chunks to our metadata list.
        # extend() adds all elements from the chunks list.
        self.chunks.extend(chunks)

        # Save the updated FAISS index and metadata to disk.
        self.save()


    # Method to save the FAISS index and document metadata.
    def save(self):

        # Save the FAISS index to the specified file.
        # str() converts the Path object into a string.
        faiss.write_index(
            self.index,
            str(INDEX_PATH)
        )

        # Open the metadata file in binary write mode ("wb").
        # This creates the file if it doesn't exist or overwrites it if it does.
        with open(METADATA_PATH, "wb") as file:

            # Serialize and save the complete chunks list into the file.
            # This preserves document text, filenames, page numbers, etc.
            pickle.dump(self.chunks, file)


    # Method to search for document chunks relevant to a user's query.
    # k=3 means we retrieve the 3 nearest chunks by default.
    def search(self, query_embedding, k=3):

        # Check whether any document chunks have been stored.
        if not self.chunks:

            # Return an empty list if there is nothing to search.
            return []

        # Convert the query embedding into a NumPy array.
        # The extra square brackets make it a 2D array.
        # FAISS expects query vectors in the shape (number of queries, dimensions).
        query_embedding = np.asarray(
            [query_embedding], dtype="float32"
        )

        # Make sure we don't request more results than the number of stored chunks.
        # For example, if only 2 chunks exist and k=3, k becomes 2.
        k = min(k, len(self.chunks))

        # Search the FAISS index for the k nearest vectors.
        # distances contains the distances from the query vector.
        # indices contains the positions of the matching vectors in the index.
        distances, indices = self.index.search(
            query_embedding, k
        )

        # Create an empty list to store the final search results.
        results = []

        # Loop through the retrieved indices.
        # enumerate() provides both the position (i) and the actual index value.
        # indices[0] is used because we are searching with only one query.
        for i, index in enumerate(indices[0]):

            # Use the retrieved FAISS index to find its corresponding chunk.
            # FAISS stores vectors, while self.chunks stores their actual text
            # and metadata in the same order.
            chunk = self.chunks[index]

            # Add the retrieved chunk and its metadata to the results list.
            results.append({

                # Actual text content of the retrieved document chunk.
                "chunk": chunk["text"],

                # Original PDF filename.
                # get() returns None if the filename key does not exist.
                "filename": chunk.get("filename"),

                # Page number from which the chunk was extracted.
                # Returns None if page_number is unavailable.
                "page_number": chunk.get("page_number"),

                # Convert the NumPy distance value into a normal Python float.
                "distance": float(distances[0][i])
            })

        # Return all retrieved chunks along with their metadata and distances.
        return results


    def delete_document(self, document_id):

        # Find chunks that belong to other documents
        remaining_chunks = []
        remaining_embeddings = []
    
        for i, chunk in enumerate(self.chunks):
    
            if chunk.get("document_id") != document_id:
    
                remaining_chunks.append(chunk)
    
                # Reconstruct the original embedding from FAISS
                embedding = self.index.reconstruct(i)
                remaining_embeddings.append(embedding)

        deleted_count = len(self.chunks) - len(remaining_chunks)

        if deleted_count == 0:
            return 0

        # Create a fresh FAISS index
        new_index = faiss.IndexFlatL2(self.index.d)

        # Add embeddings belonging to remaining documents
        if remaining_embeddings:
            embeddings = np.asarray(
                remaining_embeddings,
                dtype="float32"
            )

            new_index.add(embeddings)

        # Replace old index and metadata
        self.index = new_index
        self.chunks = remaining_chunks

        # Persist updated data
        self.save()

        return deleted_count