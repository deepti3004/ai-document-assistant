from app.services.pdf_service import extract_pages_from_pdf
from app.utils.text_chunker import chunk_pages
from app.services.embedding_service import generate_embeddings
from app.services.vector_store import VectorStore


# Create one vector store instance
vector_store = VectorStore()


def process_document(pdf_path, filename):

    # Step 1: Extract text page by page
    pages = extract_pages_from_pdf(pdf_path)

    if not pages:
        raise ValueError("No extractable text found")

    # Step 2: Create chunks while preserving page numbers
    chunks = chunk_pages(pages)

    if not chunks:
        raise ValueError("No text chunks generated")

    # Step 3: Add filename metadata to every chunk
    for chunk in chunks:
        chunk["filename"] = filename

    # Step 4: Generate embeddings from chunk text
    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    # Step 5: Store embeddings and metadata in FAISS
    vector_store.add_embeddings(embeddings, chunks)

    return {
        "total_pages": len(pages),
        "total_characters": sum(len(page["text"]) for page in pages),
        "total_chunks": len(chunks)
    }
