from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from uuid import uuid4

from app.services.document_service import (
    process_document,
    get_all_documents,
    delete_document,
    calculate_file_hash,
    find_duplicate_document
)

router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )
        
        
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MB limit"
        )

    # Step 1: Generate SHA-256 hash
    file_hash = calculate_file_hash(contents)

    # Step 2: Check for duplicate PDF
    duplicate = find_duplicate_document(file_hash)

    if duplicate:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "This PDF has already been uploaded",
                "existing_document": duplicate
            }
        )

    # Step 3: Generate document ID
    document_id = str(uuid4())
    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    try:
        file_path.write_bytes(contents)

        result = process_document(
            file_path,
            file.filename,
            document_id,
            file_hash
        )

        return {
            "message": "PDF processed and indexed successfully",
            "document_id": document_id,
            "filename": file.filename,
            **result
        }

    except ValueError as e:
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=422, detail=str(e))

    except Exception:
        
        if file_path.exists():
            file_path.unlink()
            
        raise HTTPException(
            status_code=500,
            detail="PDF processing failed"
        )

    finally:
        await file.close()


@router.get("/list")
def list_documents():

    documents = get_all_documents()

    return {
        "total_documents": len(documents),
        "documents": documents
    }


@router.delete("/{document_id}")
def delete_document_route(document_id: str):

    result = delete_document(document_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    if file_path.exists():
        file_path.unlink()

    return {
        "message": "Document deleted successfully",
        **result
    }
