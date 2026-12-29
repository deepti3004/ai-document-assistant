# 1. Conversation() creates a new conversation object.
# 2. db.add() stages it for insertion.
# 3. db.commit() saves it to SQLite.
# 4. db.refresh() retrieves its generated ID and database values.

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database.connection import get_db
from app.database.models import Conversation, Message

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)


# Request model for adding messages
class MessageRequest(BaseModel):
    role: str
    content: str


# Create a new conversation
@router.post("/")
def create_conversation(db: Session = Depends(get_db)):

    conversation = Conversation()

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return {
        "message": "Conversation created successfully",
        "conversation_id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at
    }


# Add a message to an existing conversation
@router.post("/{conversation_id}/messages")
def add_message(
    conversation_id: int,
    request: MessageRequest,
    db: Session = Depends(get_db)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    if request.role not in ["user", "assistant"]:
        raise HTTPException(
            status_code=400,
            detail="Role must be user or assistant"
        )

    message = Message(
        conversation_id=conversation_id,
        role=request.role,
        content=request.content
    )

    db.add(message)
    db.commit()
    db.refresh(message)

    return {
        "message": "Message saved successfully",
        "message_id": message.id,
        "conversation_id": message.conversation_id,
        "role": message.role,
        "content": message.content
    }
    

@router.get("/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    
    
    # Check whether the conversation exists
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    # Fetch messages with pagination
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.id).offset(offset).limit(limit).all()

    # Prepare message data including source citations
    message_list = [
        {
            "message_id": message.id,
            "role": message.role,
            "content": message.content,
            "created_at": message.created_at,
            "sources": message.sources
        }
        for message in messages
    ]

    return {
        "conversation_id": conversation_id,
        "total_messages": db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).count(),
        "messages": message_list
    }




@router.get("/")
def get_all_conversations(db: Session = Depends(get_db)):

    conversations = db.query(Conversation).order_by(
        Conversation.created_at.desc()
    ).all()

    return {
        "total_conversations": len(conversations),
        "conversations": [
            {
                "conversation_id": conversation.id,
                "title": conversation.title,
                "created_at": conversation.created_at
            }
            for conversation in conversations
        ]
    }
    
    
@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):

    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    db.delete(conversation)
    db.commit()

    return {
        "message": "Conversation deleted successfully",
        "conversation_id": conversation_id
    }