
from fastapi import FastAPI
from app.routes.document_routes import router as document_router
from app.routes.search_routes import router as search_router
from app.routes.ask_routes import router as ask_router

app = FastAPI(
    title="AI Document Assistant",
    description="Upload and process PDF documents",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "AI Document Assistant is running!"
    }


app.include_router(document_router)
app.include_router(search_router)
app.include_router(ask_router)
