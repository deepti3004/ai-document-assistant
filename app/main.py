
from fastapi import FastAPI
from app.routes.document_routes import router as document_router
from app.routes.search_routes import router as search_router
from app.routes.ask_routes import router as ask_router
from app.database.connection import engine, Base
from app.database import models
from app.routes.conversation_routes import router as conversation_router
from fastapi.middleware.cors import CORSMiddleware



# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Document Assistant",
    description="Upload and process PDF documents",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://ai-document-assistant-2-c2jk.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "AI Document Assistant is running!"
    }


app.include_router(document_router)
app.include_router(search_router)
app.include_router(ask_router)
app.include_router(conversation_router)
