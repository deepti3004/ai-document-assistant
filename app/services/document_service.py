from app.services.pdf_service import extract_text_from_pdf
from app.utils.text_chunker import chunk_text
from app.services.embedding_service import generate_embeddings
from app.services.vector_store import VectorStore


# Create one vector store instance
vector_store = VectorStore()


def process_document(pdf_path):

    # Extract text
    extracted_text = extract_text_from_pdf(pdf_path)

    if not extracted_text:
        raise ValueError("No extractable text found")

    # Split text into chunks
    chunks = chunk_text(extracted_text)

    # Generate embeddings
    embeddings = generate_embeddings(chunks)

    # Store embeddings and corresponding chunks
    vector_store.add_embeddings(embeddings, chunks)

    return {
        "total_characters": len(extracted_text),
        "total_chunks": len(chunks)
    }
