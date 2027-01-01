#APIRouter-create and organize API endpoints
#HTTPException-raise HTTP errors with status codes and messages
#BaseModel-define structure and validation rules for incoming request data
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.embedding_service import generate_embeddings
from app.services.document_service import vector_store

#prefix="/documents": Every endpoint defined in this router starts with /documents.
# tags=["Search"]: Groups this endpoint under the Search category in Swagger UI
router = APIRouter(prefix="/documents", tags=["Search"])

# Pydantic model: define the structure of the incoming search request ,query-user query,top_k-number of results requested
class SearchRequest(BaseModel):
    query: str
    top_k: int = 3


#Register API endpoint ,,,, POST /documents/search
@router.post("/search")
# incoming request data is validated against SearchRequest model.
def search_documents(request: SearchRequest):
 
    # strip() removes leading and trailing whitespace.
    # If the query is empty, we raise an HTTP exception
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

    query_embedding = generate_embeddings(
    [request.query],
    task_type="RETRIEVAL_QUERY"
    )[0]

    results = vector_store.search(
        query_embedding,
        k=request.top_k
    )

    return {
        "query": request.query,
        "total_results": len(results),
        "results": results
    }
