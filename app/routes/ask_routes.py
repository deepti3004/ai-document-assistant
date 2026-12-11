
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
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    if request.top_k < 1:
        raise HTTPException(status_code=400, detail="top_k must be at least 1")

    query_embedding = generate_embeddings([request.query])[0]

    results = vector_store.search(
        query_embedding,
        k=request.top_k
    )

    if not results:
        raise HTTPException(status_code=404, detail="No documents found. Upload a PDF first.")

    context_parts = []
    sources = []

    for i, result in enumerate(results, start=1):

        source_id = f"Source {i}"

        context_parts.append(
            f"[{source_id}]\n{result['chunk']}"
        )

        sources.append({
            "source_id": source_id,
            "filename": result["filename"],
            "page_number": result["page_number"],
            "snippet": result["chunk"][:300],
            "distance": result["distance"]
        })

    context = "\n\n".join(context_parts)

    answer = generate_answer(request.query, context)

    return {
        "question": request.query,
        "answer": answer,
        "sources": sources
    }
