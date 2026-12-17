
import hashlib

from app.services.pdf_service import extract_pages_from_pdf
from app.utils.text_chunker import chunk_pages
from app.services.embedding_service import generate_embeddings
from app.services.vector_store import VectorStore


# Create one vector store instance
vector_store = VectorStore()


def calculate_file_hash(file_content):
    return hashlib.sha256(file_content).hexdigest()


def find_duplicate_document(file_hash):

    for chunk in vector_store.chunks:

        if chunk.get("file_hash") == file_hash:
            return {
                "document_id": chunk.get("document_id"),
                "filename": chunk.get("filename")
            }

    return None


def process_document(pdf_path, filename, document_id, file_hash):

    # Step 1: Extract text page by page
    pages = extract_pages_from_pdf(pdf_path)

    if not pages:
        raise ValueError("No extractable text found")

    # Step 2: Create chunks while preserving page numbers
    chunks = chunk_pages(pages)

    if not chunks:
        raise ValueError("No text chunks generated")

    # Step 3: Add metadata to every chunk
    for chunk in chunks:
        chunk["filename"] = filename
        chunk["document_id"] = document_id
        chunk["file_hash"] = file_hash

    # Step 4: Generate embeddings
    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    # Step 5: Store embeddings and metadata
    vector_store.add_embeddings(embeddings, chunks)

    return {
        "total_pages": len(pages),
        "total_characters": sum(len(page["text"]) for page in pages),
        "total_chunks": len(chunks)
    }


def get_all_documents():

    documents = {}

    for chunk in vector_store.chunks:

        filename = chunk.get("filename", "Unknown")
        document_id = chunk.get("document_id") or f"legacy-{filename}"

        if document_id not in documents:
            documents[document_id] = {
                "document_id": document_id,
                "filename": filename,
                "total_chunks": 0,
                "pages": set()
            }

        documents[document_id]["total_chunks"] += 1

        page_number = chunk.get("page_number")

        if page_number is not None:
            documents[document_id]["pages"].add(page_number)

    result = []

    for document in documents.values():
        document["pages"] = sorted(document["pages"])
        document["total_pages"] = len(document["pages"])
        result.append(document)

    return result


def delete_document(document_id):

    deleted_count = vector_store.delete_document(document_id)

    if deleted_count == 0:
        return None

    return {
        "document_id": document_id,
        "deleted_chunks": deleted_count
    }
