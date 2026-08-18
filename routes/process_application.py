import json
from io import BytesIO
from typing import Any, Dict, List

import httpx
from fastapi import (
    APIRouter,
    HTTPException,
    UploadFile,
)
from pydantic import BaseModel, Field

from routes.document import process_documents


router = APIRouter()


ALLOWED_DOCUMENT_TYPES = {
    "AADHAAR",
    "PAN",
    "PAYSLIP",
    "FORM16",
    "BANK_STATEMENT",
}


MAX_DOCUMENTS = 5
MAX_FILE_SIZE = 10 * 1024 * 1024


class ApplicationDocument(BaseModel):
    document_type: str
    url: str
    file_name: str | None = None


class ProcessApplicationRequest(BaseModel):
    application_id: str
    application_data: Dict[str, Any] = Field(
        default_factory=dict
    )
    documents: List[ApplicationDocument] = Field(
        default_factory=list
    )


def is_allowed_cloudinary_url(url: str) -> bool:
    return (
        url.startswith(
            "https://res.cloudinary.com/"
        )
        or url.startswith(
            "http://res.cloudinary.com/"
        )
    )


async def download_cloudinary_file(
    client: httpx.AsyncClient,
    url: str,
) -> bytes:

    response = await client.get(
        url,
        follow_redirects=True,
    )

    response.raise_for_status()

    content = response.content

    if not content:
        raise ValueError(
            "Downloaded document is empty"
        )

    if len(content) > MAX_FILE_SIZE:
        raise ValueError(
            "Document size exceeds 10 MB"
        )

    return content


@router.post("/process-application")
async def process_application(
    payload: ProcessApplicationRequest,
):

    if not payload.application_id.strip():
        raise HTTPException(
            status_code=400,
            detail="application_id is required",
        )

    if not payload.documents:
        raise HTTPException(
            status_code=400,
            detail="At least one document is required",
        )

    if len(payload.documents) > MAX_DOCUMENTS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Maximum {MAX_DOCUMENTS} documents "
                "are supported"
            ),
        )

    seen_types = set()

    for document in payload.documents:

        document_type = (
            document.document_type
            .strip()
            .upper()
        )

        if document_type not in ALLOWED_DOCUMENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Unsupported document type: "
                    f"{document.document_type}"
                ),
            )

        if document_type in seen_types:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Duplicate document type: "
                    f"{document_type}"
                ),
            )

        seen_types.add(document_type)

        if not document.url.strip():
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Document URL is missing for "
                    f"{document_type}"
                ),
            )

        if not is_allowed_cloudinary_url(
            document.url
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Invalid Cloudinary URL for "
                    f"{document_type}"
                ),
            )

    temporary_uploads: List[UploadFile] = []

    try:

        timeout = httpx.Timeout(
            connect=15.0,
            read=120.0,
            write=30.0,
            pool=30.0,
        )

        async with httpx.AsyncClient(
            timeout=timeout
        ) as client:

            for document in payload.documents:

                file_bytes = (
                    await download_cloudinary_file(
                        client,
                        document.url,
                    )
                )

                filename = (
                    document.file_name
                    or (
                        document.document_type
                        .lower()
                        + ".bin"
                    )
                )

                temporary_upload = UploadFile(
                    filename=filename,
                    file=BytesIO(file_bytes),
                )

                temporary_uploads.append(
                    temporary_upload
                )

        application_data = (
            payload.application_data.copy()
        )

        application_data[
            "application_id"
        ] = payload.application_id

        response = await process_documents(
            application_data=json.dumps(
                application_data,
                ensure_ascii=False,
            ),
            documents=temporary_uploads,
        )

        return {
            "success": True,
            "application_id": (
                payload.application_id
            ),
            "data": response,
        }

    except httpx.HTTPError as error:

        raise HTTPException(
            status_code=502,
            detail=(
                "Failed to download one or more "
                f"Cloudinary documents: {str(error)}"
            ),
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                "GenAI application processing failed: "
                f"{str(error)}"
            ),
        )

    finally:

        for temporary_upload in temporary_uploads:

            try:
                await temporary_upload.close()

            except Exception:
                pass