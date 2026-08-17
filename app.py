from fastapi import FastAPI
from routes.document import router as document_router

app = FastAPI(
    title="Loan Document Processing API"
)

app.include_router(document_router)

@app.get("/")
def home():
    return {
        "message": "Loan Processing API Running"
    }