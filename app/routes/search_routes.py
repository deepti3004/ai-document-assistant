
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.embedding_service import generate_embeddings
from app.services.document_service import vector_store


router = APIRouter(prefix="/documents", tags=["Search"])


class SearchRequest(BaseModel):
    query: str
    top_k: int = 3


@router.post("/search")
def search_documents(request: SearchRequest):

    if not request.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty"
        )

    if request.top_k < 1:
        raise HTTPException(
            status_code=400,
            detail="top_k must be at least 1"
        )

    query_embedding = generate_embeddings([request.query])[0]

    results = vector_store.search(
        query_embedding,
        k=request.top_k
    )

    return {
        "query": request.query,
        "total_results": len(results),
        "results": results
    }
