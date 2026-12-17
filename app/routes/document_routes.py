
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from uuid import uuid4

from app.services.document_service import (
    process_document,
    get_all_documents,
    delete_document,
    calculate_file_hash
)

# prefix: Every endpoint defined in this router starts with /documents.
# tags: Groups these endpoints under "Documents" in Swagger UI.
router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = Path("uploads")

# Creates the uploads directory if it doesn't already exist.
# exist_ok=True prevents FileExistsError if the directory exists.
UPLOAD_DIR.mkdir(exist_ok=True)


# --------------------------------------------------
# GET: List all uploaded documents
# --------------------------------------------------

@router.get("/list")
def list_documents():

    # Fetches metadata of all uploaded documents
    # from the document service.
    documents = get_all_documents()

    # Returns the total number of documents and their details.
    # len(documents) calculates the number of uploaded documents.
    return {
        "total_documents": len(documents),
        "documents": documents
    }


# --------------------------------------------------
# POST: Upload a PDF
# --------------------------------------------------

@router.post("/upload")
# async: Allows asynchronous I/O operations without blocking
# the event loop.
#
# UploadFile: Represents the uploaded file.
# File(...): Makes the file required and indicates that it
# comes through a multipart/form-data request.

async def upload_document(file: UploadFile = File(...)):

    # Step 1: Validate the uploaded file.
    # Path(file.filename).suffix extracts the file extension.
    # lower() makes the extension check case-insensitive.
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Step 2: Read the uploaded file.
    # await waits for the asynchronous read operation to complete.
    contents = await file.read()
    file_hash = calculate_file_hash(contents)

    # Step 3: Check whether the uploaded file is empty.
    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    # Step 4: Generate a unique document ID.
    # uuid4() generates a random UUID (Universally Unique Identifier).
    # str() converts the UUID object into a string.
    #
    # This ID helps distinguish documents even if multiple
    # uploaded PDFs have the same filename.
    document_id = str(uuid4())

    # Step 5: Generate the file storage path.
    # The / operator joins path components.
    # The actual stored filename is the unique document ID.
    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    try:

        # Step 6: Save the uploaded PDF in the uploads directory.
        # write_bytes() writes the PDF contents as binary data.
        file_path.write_bytes(contents)

        # Step 7: Process the PDF using the document service.
        #
        # process_document() handles:
        # - PDF text extraction
        # - Text chunking
        # - Embedding generation
        # - FAISS indexing
        # - Document metadata storage
        #
        # document_id links the chunks and metadata
        # to this particular uploaded document.
        result = process_document(
            file_path,
            file.filename,
            document_id,
            file_hash
        )

        # Step 8: Return the upload and processing information.
        #
        # **result unpacks the dictionary returned by
        # process_document() into this response dictionary.
        return {
            "message": "PDF processed and indexed successfully",
            "document_id": document_id,
            "filename": file.filename,
            **result
        }

    # Handles invalid document content or processing errors
    # explicitly raised as ValueError.
    # HTTP 422 means the server understood the request
    # but could not process the supplied content.
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Handles unexpected errors during saving or processing.
    # HTTP 500 indicates an internal server error.
    except Exception as e:
        print(f"PDF processing error: {e}")
        raise HTTPException(
            status_code=500,
            detail="PDF processing failed"
        )

    finally:
        # Closes the uploaded file and releases its resources.
        # This executes whether processing succeeds or fails.
        await file.close()
        
        
        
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
