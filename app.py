# from fastapi import FastAPI
# from routes.document import router as document_router

# app = FastAPI(
#     title="Loan Document Processing API"
# )

# app.include_router(document_router)

# @app.get("/")
# def home():
#     return {
#         "message": "Loan Processing API Running"
#     }


from fastapi import FastAPI

from routes.document import router as document_router
from routes.process_application import (
    router as process_application_router,
)

app = FastAPI(
    title="Loan Document Processing API"
)

app.include_router(
    document_router
)

app.include_router(
    process_application_router
)


@app.get("/")
def home():
    return {
        "message": "Loan Processing API Running"
    }