from fastapi import APIRouter, HTTPException, Depends  # Imports FastAPI tools for creating routes, handling errors, and injecting dependencies
from pydantic import BaseModel  # Imports BaseModel to define and validate request data
from sqlalchemy.orm import Session  # Imports Session to interact with the database

from app.services.document_service import vector_store  # Imports the FAISS vector store used to search document chunks
from app.services.embedding_service import generate_embeddings  # Imports the function that converts text into numerical embeddings
from app.services.llm_service import generate_answer, rewrite_query  # Imports the function that sends context and questions to Gemini
from app.database.connection import get_db  # Imports the function that provides a database session
from app.database.models import Conversation, Message  # Imports database models for conversations and messages


router = APIRouter(prefix="/documents", tags=["RAG"])  # Creates a router; all routes here start with /documents


class AskRequest(BaseModel):  # Defines the structure of the request body for the /ask API
    query: str  # Stores the question asked by the user
    top_k: int = 3  # Specifies how many relevant document chunks FAISS should return; default is 3
    conversation_id: int | None = None  # Stores the conversation ID; None means no existing conversation was provided


@router.post("/ask")  # Creates a POST API endpoint at /documents/ask
def ask_question(request: AskRequest, db: Session = Depends(get_db)):  # Receives request data and automatically gets a database session

    if not request.query.strip():  # Removes surrounding spaces and checks whether the question is empty
        raise HTTPException(status_code=400, detail="Question cannot be empty")  # Returns HTTP 400 if the question is empty

    if request.top_k < 1:  # Checks whether the requested number of document chunks is valid
        raise HTTPException(status_code=400, detail="top_k must be at least 1")  # Returns HTTP 400 if top_k is less than 1

    conversation = None  # Initially assumes that no conversation has been selected
    user_message = None  # Initially assumes that no user message has been created

    # Checks whether the user has provided an existing conversation ID
    if request.conversation_id is not None:  # Executes this block only when a conversation ID is provided

        conversation = db.query(Conversation).filter(  # Starts a database query to find the conversation
            Conversation.id == request.conversation_id  # Matches the database conversation ID with the provided ID
        ).first()  # Returns the first matching conversation, or None if it does not exist

        # Returns an error if the conversation does not exist
        if not conversation:  # Checks whether the database query returned None
            raise HTTPException(  # Raises an HTTP error
                status_code=404,  # Sets the HTTP status code to 404 (Not Found)
                detail="Conversation not found"  # Sends an error message to the user
            )

        # Creates a new database message for the user's question
        user_message = Message(  # Creates an object of the Message database model
            conversation_id=conversation.id,  # Links this message to the selected conversation
            role="user",  # Identifies the sender as the user
            content=request.query  # Stores the actual question asked by the user
        )
        
        # Generate a title from the first question
        if conversation.title == "New Conversation":
            conversation.title = request.query[:50]

        db.add(user_message)  # Adds the new message to the database session
        db.commit()  # Saves the user's message permanently in the database

    conversation_history = []  # Creates an empty list to store previous messages

    if conversation:  # Checks whether an existing conversation was selected

        previous_messages = db.query(Message).filter(  # Starts querying messages from the database
            Message.conversation_id == conversation.id,  # Selects messages belonging to this conversation
            Message.id != user_message.id  # Excludes the current question because it was just saved
        ).order_by(Message.id).all()  # Arranges messages in ascending ID order and fetches all of them

        conversation_history = [  # Converts database messages into a Python list
            {
                "role": message.role,  # Stores whether the message was sent by the user or assistant
                "content": message.content  # Stores the actual message text
            }
            for message in previous_messages  # Repeats this process for every previous message
        ]

    # Generates an embedding for the user's current question
    standalone_query = rewrite_query(
    request.query,
    conversation_history
    )

    query_embedding = generate_embeddings(
    [standalone_query],
    task_type="RETRIEVAL_QUERY"
    )[0] # Converts the question into a numerical vector

    # Searches FAISS for relevant document chunks
    results = vector_store.search(  # Calls the search method of the FAISS vector store
        query_embedding,  # Passes the question embedding to find similar document chunks
        k=request.top_k  # Specifies the maximum number of results to return
    )

    if not results:  # Checks whether FAISS returned any matching document chunks
        raise HTTPException(status_code=404, detail="No documents found. Upload a PDF first.")  # Returns an error if no documents are available

    context_parts = []  # Creates a list to store the relevant text chunks
    sources = []  # Creates a list to store information about where each chunk came from

    for i, result in enumerate(results, start=1):  # Iterates through search results, starting numbering from 1

        source_id = f"Source {i}"  # Creates labels such as Source 1, Source 2, etc.

        context_parts.append(  # Adds the current document chunk to the context list
            f"[{source_id}]\n{result['chunk']}"  # Adds a source label followed by the actual document text
        )

        sources.append({  # Stores metadata about the current document chunk
            "source_id": source_id,  # Stores the source label
            "filename": result["filename"],  # Stores the PDF filename
            "page_number": result["page_number"],  # Stores the page number where the chunk was found
            "snippet": result["chunk"][:300],  # Stores only the first 300 characters as a preview
            "distance": result["distance"]  # Stores the FAISS distance score
        })

    context = "\n\n".join(context_parts)  # Combines all document chunks into one string separated by blank lines

    answer = generate_answer(request.query, context, conversation_history)  # Sends the question and retrieved document context to Gemini

    if conversation:
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=answer,
            sources=sources
        )

        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
    
    
    return {  # Returns the API response as JSON
        "question": request.query,  # Returns the original question
        "answer": answer,  # Returns the answer generated by Gemini
        "sources": sources  # Returns the document sources used to generate the answer
    }


