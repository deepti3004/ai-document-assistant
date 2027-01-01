import pickle
import shutil
from pathlib import Path

import faiss
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

from app.services.embedding_service import (
    generate_embeddings,
    EMBEDDING_DIMENSION
)

STORAGE_DIR = Path("storage")

INDEX_PATH = STORAGE_DIR / "faiss.index"
METADATA_PATH = STORAGE_DIR / "chunks.pkl"

BACKUP_PATH = STORAGE_DIR / "faiss_old.index"


def rebuild_index():

    if not METADATA_PATH.exists():
        raise FileNotFoundError("chunks.pkl not found.")

    if not INDEX_PATH.exists():
        raise FileNotFoundError("Existing FAISS index not found.")

    # Load existing chunk metadata
    with open(METADATA_PATH, "rb") as file:
        chunks = pickle.load(file)

    if not chunks:
        print("No chunks found. Nothing to rebuild.")
        return

    print(f"Found {len(chunks)} chunks.")

    # Extract text from each chunk
    texts = [chunk["text"] for chunk in chunks]

    # Generate new Gemini embeddings
    print("Generating Gemini embeddings...")
    embeddings = generate_embeddings(
        texts,
        task_type="RETRIEVAL_DOCUMENT"
    )

    # Create a new FAISS index
    new_index = faiss.IndexFlatL2(EMBEDDING_DIMENSION)

    new_index.add(embeddings)

    # Verify vector count
    if new_index.ntotal != len(chunks):
        raise ValueError("Vector count does not match chunk count.")

    # Back up the old index
    shutil.copy2(INDEX_PATH, BACKUP_PATH)

    # Save the new index
    temp_path = STORAGE_DIR / "faiss_new.index"
    faiss.write_index(new_index, str(temp_path))
    temp_path.replace(INDEX_PATH)

    print("Index rebuilt successfully!")
    print(f"Total vectors: {new_index.ntotal}")
    print(f"New dimension: {new_index.d}")
    print(f"Old index backup: {BACKUP_PATH}")


if __name__ == "__main__":
    rebuild_index()