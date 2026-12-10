from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.document_service import vector_store
from app.services.embedding_service import generate_embeddings
from app.services.llm_service import generate_answer


router = APIRouter(prefix="/documents", tags=["RAG"])


class AskRequest(BaseModel):
    query: str
    top_k: int = 3


@router.post("/ask")
def ask_question(request: AskRequest):

    if not request.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    if request.top_k < 1:
        raise HTTPException(
            status_code=400,
            detail="top_k must be at least 1"
        )

    # Step 1: Generate query embedding
    query_embedding = generate_embeddings([request.query])[0]

    # Step 2: Retrieve relevant chunks from FAISS
    results = vector_store.search(
        query_embedding,
        k=request.top_k
    )

    if not results:
        raise HTTPException(
            status_code=404,
            detail="No documents found. Upload a PDF first."
        )

    # Step 3: Combine retrieved chunks into context
    context = "\n\n".join(
        result["chunk"] for result in results
    )

    # Step 4: Generate answer using Gemini
    answer = generate_answer(
        request.query,
        context
    )

    return {
        "question": request.query,
        "answer": answer,
        "sources": results
    }
