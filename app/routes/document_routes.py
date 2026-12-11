
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from uuid import uuid4

from app.services.document_service import process_document

# prefix: Every endpoint defined in this router starts with /documents.
# tags: Groups these endpoints under "Documents" in Swagger UI.
router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = Path("uploads")  # Creates a Path object representing the uploads directory.
UPLOAD_DIR.mkdir(exist_ok=True)  # Creates the directory if it doesn't exist.
# exist_ok=True prevents FileExistsError if the directory already exists.

# HTTP POST: Used because the client is sending a PDF file to the server.
@router.post("/upload")

# async: Allows asynchronous I/O operations without blocking the event loop.
# UploadFile: Represents the uploaded file.
# File(...): Marks the file as required and indicates that it comes through
# a multipart/form-data request.
async def upload_document(file: UploadFile = File(...)):

    # Validate PDF extension.
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Read the uploaded file.
    # await waits for the asynchronous read operation to complete
    # without blocking the event loop.
    contents = await file.read()

    # Validate that the uploaded file is not empty.
    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    # Generate a unique document ID.
    # uuid4() generates a random UUID (Universally Unique Identifier).
    document_id = str(uuid4())

    # The / operator joins path components to create the complete file path.
    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    try:
        # Save the uploaded PDF to the uploads directory.
        # write_bytes() writes the file contents as binary data.
        file_path.write_bytes(contents)

        # Process the PDF using the document service.
        # process_document() handles document processing and indexing,
        # such as text extraction, chunking, embedding generation,
        # and storing embeddings in the vector store.
        result = process_document(file_path, file.filename)

        # Return the upload information along with the processing results.
        # **result unpacks the dictionary returned by process_document()
        # and includes its key-value pairs in the response.
        return {
            "message": "PDF processed and indexed successfully",
            "document_id": document_id,
            "filename": file.filename,
            **result
        }

    # Catches ValueError raised during document processing and converts it
    # into an HTTP 422 (Unprocessable Entity) response.
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Catches unexpected errors and returns a generic HTTP 500 response.
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="PDF processing failed"
        )

    finally:
        # Asynchronously closes the uploaded file and releases its resources.
        # await ensures the close operation completes.
        await file.close()
