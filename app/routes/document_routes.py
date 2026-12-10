
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from uuid import uuid4

from app.services.pdf_service import extract_text_from_pdf
from app.utils.text_chunker import chunk_text

#prefix parameter :Every endpoint in this router starts with /documents
# tags=["Documents"]: Groups these endpoints under Documents in Swagger UI.
router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = Path("uploads") #creates path representing uploads directory
UPLOAD_DIR.mkdir(exist_ok=True) #creates directory if it doesn't exist ,
# exist_ok=True mean ? doesn't exist create it -don't throw an FileExistsError i it already exists

# HTTP POST:Because we're sending data (a PDF file) to the server.
@router.post("/upload")
# operations involving asynchronous I/O can be awaited without blocking the event loop.
# UploadFile defines the uploaded file type; File(...) marks the parameter as required and indicates it comes from a multipart form-data request.
async def upload_document(file: UploadFile = File(...)):

    # Validate PDF extension
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Read uploaded file .await waits for it to complete without blocking the event loop.
    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    # Generate unique filename ===uuid4() generates a random, unique UUID (Universally Unique Identifier).
    document_id = str(uuid4())
    #/ operator joins path components to create the complete file path.
    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    try:
        # Save PDF write_bytes()-writes binary data
        file_path.write_bytes(contents)

        # Extract text
        extracted_text = extract_text_from_pdf(file_path)

        #if file scanned(image based),empty,contains no extractable text HTTP 422 Unprocessable Entity
        if not extracted_text:
            raise HTTPException(
                status_code=422,
                detail="No extractable text found in PDF"
            )

        # Generate chunks
        chunks = chunk_text(extracted_text)

        return {
            "message": "PDF processed successfully",
            "document_id": document_id,
            "filename": file.filename,
            "total_characters": len(extracted_text),
            "total_chunks": len(chunks),
            "chunks": chunks
        }
        
    #  Catches intentionally raised `HTTPException` errors and re-raises them.
    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="PDF processing failed"
        )

    finally:
        await file.close() #await file.close() asynchronously closes the uploaded file and releases its associated resources; await waits for the operation to complete.
