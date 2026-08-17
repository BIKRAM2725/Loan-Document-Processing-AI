from fastapi import APIRouter, UploadFile, File, Form
from typing import List, Dict, Any

import os
import uuid
import json
from datetime import datetime
import logging

from services.ocr_service import extract_document_data
from services.document_parser_service import (
    normalize_document_results
)
from services.extractor_service import extract_fields
from services.validation_service import validate_document
from services.cross_validation_service import (
    cross_validate_documents
)
from services.evidence_reconciliation_service import (
    reconcile_documents
)
from services.consistency_summary_service import (
    generate_consistency_summary
)
from services.digital_profile_service import (
    build_digital_applicant_profile
)
from services.application_reconciliation_service import (
    reconcile_application_with_document_profile
)


router = APIRouter()


UPLOAD_DIR = "uploads"


os.makedirs(
    UPLOAD_DIR,
    exist_ok=True
)


ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".pdf"
}


MAX_FILE_SIZE = 10 * 1024 * 1024


logger = logging.getLogger(
    "loan-document-processing"
)


def get_extension(
    filename: str
) -> str:

    if not filename:
        return ""

    return os.path.splitext(
        filename
    )[1].lower()


async def save_uploaded_file(
    document: UploadFile,
    filepath: str
) -> int:

    total_bytes = 0

    with open(
        filepath,
        "wb"
    ) as buffer:

        while True:

            chunk = await document.read(
                1024 * 1024
            )

            if not chunk:
                break

            total_bytes += len(
                chunk
            )

            if total_bytes > MAX_FILE_SIZE:

                raise ValueError(
                    "File size exceeds 10 MB limit"
                )

            buffer.write(
                chunk
            )

    return total_bytes


def create_failed_result(
    filename: str,
    original_filename: str,
    message: str
) -> Dict[str, Any]:

    return {
        "processing_status": "FAILED",
        "file_name": filename,
        "original_file_name": original_filename,
        "document_type": None,
        "document_category": None,
        "document_data": {},
        "structured_data": {},
        "validation": {
            "validation_status": "FAIL",
            "total_checks": 0,
            "passed_checks": 0,
            "failed_checks": 1,
            "checks": [],
            "errors": [
                message
            ]
        }
    }


def combine_page_results(
    normalized_results: List[Dict[str, Any]],
    filepath: str
) -> Dict[str, Any]:

    if len(
        normalized_results
    ) == 1:

        return normalized_results[0]

    combined_blocks = []
    combined_texts = []
    combined_words = []
    combined_tables = []

    page_metadata = []

    total_width = 0
    total_height = 0

    for page_index, page in enumerate(
        normalized_results
    ):

        document_info = page.get(
            "document",
            {}
        )

        width = document_info.get(
            "width"
        )

        height = document_info.get(
            "height"
        )

        if isinstance(
            width,
            (int, float)
        ):

            total_width = max(
                total_width,
                width
            )

        if isinstance(
            height,
            (int, float)
        ):

            total_height += height

        blocks = page.get(
            "blocks",
            []
        )

        for block in blocks:

            if not isinstance(
                block,
                dict
            ):
                continue

            block_copy = dict(
                block
            )

            block_copy[
                "page"
            ] = page_index + 1

            combined_blocks.append(
                block_copy
            )

        ocr = page.get(
            "ocr",
            {}
        )

        if isinstance(
            ocr,
            dict
        ):

            texts = ocr.get(
                "texts",
                []
            )

            words = ocr.get(
                "words",
                []
            )

            if isinstance(
                texts,
                list
            ):

                combined_texts.extend(
                    texts
                )

            if isinstance(
                words,
                list
            ):

                for word in words:

                    if not isinstance(
                        word,
                        dict
                    ):
                        continue

                    word_copy = dict(
                        word
                    )

                    word_copy[
                        "page"
                    ] = page_index + 1

                    combined_words.append(
                        word_copy
                    )

        tables = page.get(
            "tables",
            []
        )

        if isinstance(
            tables,
            list
        ):

            for table in tables:

                if not isinstance(
                    table,
                    dict
                ):
                    continue

                table_copy = dict(
                    table
                )

                table_copy[
                    "page"
                ] = page_index + 1

                combined_tables.append(
                    table_copy
                )

        page_metadata.append(
            {
                "page": page_index + 1,
                "document": document_info,
                "preprocessing": page.get(
                    "preprocessing",
                    {}
                ),
                "capabilities": page.get(
                    "capabilities",
                    {}
                )
            }
        )

    return {
        "document": {
            "file_path": filepath,
            "page_count": len(
                normalized_results
            ),
            "width": total_width or None,
            "height": total_height or None
        },
        "preprocessing": {
            "page_count": len(
                normalized_results
            )
        },
        "blocks": combined_blocks,
        "ocr": {
            "texts": combined_texts,
            "words": combined_words
        },
        "tables": combined_tables,
        "capabilities": {
            "table_recognition": any(
                page.get(
                    "capabilities",
                    {}
                ).get(
                    "table_recognition",
                    False
                )
                for page in normalized_results
            ),
            "formula_recognition": any(
                page.get(
                    "capabilities",
                    {}
                ).get(
                    "formula_recognition",
                    False
                )
                for page in normalized_results
            ),
            "chart_recognition": any(
                page.get(
                    "capabilities",
                    {}
                ).get(
                    "chart_recognition",
                    False
                )
                for page in normalized_results
            ),
            "region_detection": any(
                page.get(
                    "capabilities",
                    {}
                ).get(
                    "region_detection",
                    False
                )
                for page in normalized_results
            )
        },
        "pages": page_metadata
    }


def build_application_document_profile(
    digital_profile: Dict[str, Any]
) -> Dict[str, Any]:
    """Create the field shape expected by application reconciliation."""

    profile = (
        digital_profile
        if isinstance(digital_profile, dict)
        else {}
    )

    source_sections = {
        "applicant": "applicant",
        "identity": "applicant",
        "employment": "employment",
        "income": "income",
        "banking": "banking",
        "tax": "tax",
        "business": "business",
        "agriculture": "agriculture",
        "property": "property"
    }

    adapted_profile: Dict[str, Any] = {}

    for target_section, source_section in source_sections.items():
        source = profile.get(
            source_section,
            {}
        )

        if not isinstance(
            source,
            dict
        ):
            source = {}

        fields = source.get(
            "fields",
            {}
        )

        if not isinstance(
            fields,
            dict
        ):
            fields = {}

        adapted_section = {
            "fields": fields
        }

        for field_name, field_data in fields.items():
            if not isinstance(
                field_data,
                dict
            ):
                continue

            adapted_section[
                field_name
            ] = field_data.get(
                "value"
            )

        adapted_profile[
            target_section
        ] = adapted_section

    return adapted_profile


@router.post(
    "/process-documents"
)
async def process_documents(
    application_data: str = Form("{}"),
    documents: List[UploadFile] = File(...)
):

    if not documents:

        return {
            "success": False,
            "message": (
                "At least one document "
                "must be uploaded"
            )
        }

    try:

        parsed_application_data = json.loads(
            application_data
            or "{}"
        )

    except json.JSONDecodeError:

        return {
            "success": False,
            "error": (
                "Invalid application_data JSON"
            )
        }

    if not isinstance(
        parsed_application_data,
        dict
    ):

        return {
            "success": False,
            "error": (
                "application_data must be a JSON object"
            )
        }

    results = []

    for document in documents:

        original_filename = (
            document.filename
            or "unknown_file"
        )

        extension = get_extension(
            original_filename
        )

        if extension not in ALLOWED_EXTENSIONS:

            results.append(
                create_failed_result(
                    "",
                    original_filename,
                    (
                        "Unsupported file type: "
                        f"{extension or 'unknown'}"
                    )
                )
            )

            continue

        filename = (
            f"{uuid.uuid4().hex}_"
            f"{datetime.now().strftime('%Y%m%d%H%M%S')}"
            f"{extension}"
        )

        filepath = os.path.join(
            UPLOAD_DIR,
            filename
        )

        logger.info(
            "Processing document: %s",
            original_filename
        )

        try:

            await save_uploaded_file(
                document,
                filepath
            )

        except Exception as error:

            logger.exception(
                "File save failed"
            )

            results.append(
                create_failed_result(
                    filename,
                    original_filename,
                    f"File save failed: {error}"
                )
            )

            continue

        try:

            parser_results = (
                extract_document_data(
                    filepath
                )
            )

        except Exception as error:

            logger.exception(
                "PP-StructureV3 failed"
            )

            results.append(
                create_failed_result(
                    filename,
                    original_filename,
                    (
                        "Document parsing failed: "
                        f"{error}"
                    )
                )
            )

            continue

        try:

            normalized_results = (
                normalize_document_results(
                    parser_results
                )
            )

        except Exception as error:

            logger.exception(
                "Document normalization failed"
            )

            results.append(
                create_failed_result(
                    filename,
                    original_filename,
                    (
                        "Document normalization "
                        f"failed: {error}"
                    )
                )
            )

            continue

        if not normalized_results:

            results.append(
                create_failed_result(
                    filename,
                    original_filename,
                    (
                        "Document parser returned "
                        "no usable result"
                    )
                )
            )

            continue

        document_data = combine_page_results(
            normalized_results,
            filepath
        )

        try:

            structured_data = extract_fields(
                document_data
            )

            if not isinstance(
                structured_data,
                dict
            ):

                raise ValueError(
                    "LLM returned invalid "
                    "structured data"
                )

        except Exception as error:

            logger.exception(
                "LLM extraction failed"
            )

            results.append(
                {
                    "processing_status": "FAILED",
                    "file_name": filename,
                    "original_file_name": (
                        original_filename
                    ),
                    "document_type": None,
                    "document_category": None,
                    "document_data": document_data,
                    "structured_data": {},
                    "validation": {
                        "validation_status": "FAIL",
                        "total_checks": 0,
                        "passed_checks": 0,
                        "failed_checks": 1,
                        "checks": [],
                        "errors": [
                            (
                                "LLM extraction failed: "
                                f"{error}"
                            )
                        ]
                    }
                }
            )

            continue

        understanding = (
            structured_data.get(
                "document_understanding",
                {}
            )
            or {}
        )

        if not isinstance(
            understanding,
            dict
        ):

            understanding = {}

        document_type = (
            understanding.get(
                "subtype"
            )
        )

        document_category = (
            understanding.get(
                "category"
            )
        )

        try:

            validation_result = (
                validate_document(
                    structured_data
                )
            )

        except Exception as error:

            logger.exception(
                "Document validation failed"
            )

            validation_result = {
                "validation_status": "FAIL",
                "total_checks": 0,
                "passed_checks": 0,
                "failed_checks": 1,
                "checks": [],
                "errors": [
                    (
                        "Validation error: "
                        f"{error}"
                    )
                ]
            }

        if (
            validation_result.get(
                "validation_status"
            ) == "PASS"
        ):

            processing_status = (
                "PROCESSED"
            )

        else:

            processing_status = (
                "REVIEW"
            )

        results.append(
            {
                "processing_status": (
                    processing_status
                ),
                "file_name": filename,
                "original_file_name": (
                    original_filename
                ),
                "document_type": (
                    document_type
                ),
                "document_category": (
                    document_category
                ),
                "document_data": (
                    document_data
                ),
                "structured_data": (
                    structured_data
                ),
                "validation": (
                    validation_result
                )
            }
        )

    processed_documents = [
        document
        for document in results
        if document.get(
            "structured_data"
        )
    ]

    failed_documents = [
        document
        for document in results
        if document.get(
            "processing_status"
        ) == "FAILED"
    ]

    review_documents = [
        document
        for document in results
        if document.get(
            "processing_status"
        ) == "REVIEW"
    ]

    passed_documents = [
        document
        for document in results
        if document.get(
            "validation",
            {}
        ).get(
            "validation_status"
        ) == "PASS"
    ]

    try:

        if processed_documents:

            cross_validation = (
                cross_validate_documents(
                    processed_documents
                )
            )

        else:

            cross_validation = {
                "status": "NOT_ASSESSABLE",
                "total_documents": 0,
                "total_discrepancies": 0,
                "critical_discrepancies": 0,
                "high_discrepancies": 0,
                "medium_discrepancies": 0,
                "discrepancies": []
            }

    except Exception as error:

        logger.exception(
            "Cross-document validation failed"
        )

        cross_validation = {
            "status": "REVIEW",
            "total_documents": len(
                processed_documents
            ),
            "total_discrepancies": 0,
            "critical_discrepancies": 0,
            "high_discrepancies": 0,
            "medium_discrepancies": 0,
            "discrepancies": [],
            "error": str(
                error
            )
        }

    try:

        if processed_documents:

            evidence_reconciliation = (
                reconcile_documents(
                    processed_documents
                )
            )

        else:

            evidence_reconciliation = {
                "status": "NOT_ASSESSABLE",
                "consistency": {
                    "score": None,
                    "status": "NOT_ASSESSABLE",
                    "weighted_fields": 0,
                    "comparable_fields": 0,
                    "consistent_fields": 0,
                    "review_fields": 0,
                    "conflict_fields": 0,
                    "single_source_fields": 0,
                    "not_comparable_fields": 0
                },
                "reconciled_data": {},
                "conflicts": [],
                "llm_reconciliation": {
                    "used": False
                }
            }

    except Exception as error:

        logger.exception(
            "Evidence reconciliation failed"
        )

        evidence_reconciliation = {
            "status": "REVIEW",
            "consistency": {
                "score": None,
                "status": "REVIEW",
                "weighted_fields": 0,
                "comparable_fields": 0,
                "consistent_fields": 0,
                "review_fields": 0,
                "conflict_fields": 0,
                "single_source_fields": 0,
                "not_comparable_fields": 0
            },
            "reconciled_data": {},
            "conflicts": [],
            "error": str(
                error
            ),
            "llm_reconciliation": {
                "used": False
            }
        }

    try:

        if processed_documents:

            consistency_summary = (
                generate_consistency_summary(
                    cross_validation,
                    evidence_reconciliation
                )
            )

        else:

            consistency_summary = {
                "summary": (
                    "Consistency assessment was "
                    "not possible because no document "
                    "was successfully processed."
                ),
                "consistency_explanation": (
                    "No structured document evidence "
                    "was available for reconciliation."
                ),
                "risk_level": "HIGH",
                "manual_review_required": True,
                "key_consistent_evidence": [],
                "key_discrepancies": [],
                "period_differences": []
            }

    except Exception as error:

        logger.exception(
            "Consistency summary generation failed"
        )

        consistency_summary = {
            "summary": (
                "Consistency summary could not "
                "be generated."
            ),
            "consistency_explanation": str(
                error
            ),
            "risk_level": "MEDIUM",
            "manual_review_required": True,
            "key_consistent_evidence": [],
            "key_discrepancies": [],
            "period_differences": [],
            "llm_error": str(
                error
            )
        }

    try:

        document_only_profile = (
            build_digital_applicant_profile(
                processed_documents,
                cross_validation,
                evidence_reconciliation,
                consistency_summary
            )
        )

    except Exception as error:

        logger.exception(
            "Digital applicant profile generation failed"
        )

        document_only_profile = {
            "profile_version": "2.0",
            "profile_status": "BLOCKED",
            "verification": {
                "overall": {
                    "score": None,
                    "status": "CRITICAL",
                    "indicator": "RED",
                    "manual_review_required": True
                },
                "critical_flags": [
                    {
                        "severity": "CRITICAL",
                        "reason": str(
                            error
                        )
                    }
                ],
                "warnings": []
            },
            "loan_decision": {
                "status": "NOT_EVALUATED"
            },
            "rag": {
                "status": "REVIEW_REQUIRED"
            }
        }

    try:

        application_document_profile = (
            build_application_document_profile(
                document_only_profile
            )
        )

        application_reconciliation = (
            reconcile_application_with_document_profile(
                parsed_application_data,
                application_document_profile
            )
        )

    except Exception as error:

        logger.exception(
            "Application reconciliation failed"
        )

        application_reconciliation = {
            "status": "REVIEW_REQUIRED",
            "application_consistency": {
                "score": None,
                "status": "NOT_ASSESSABLE",
                "indicator": "GRAY",
                "comparable_fields": 0,
                "matched_fields": 0,
                "conflict_fields": 0,
                "critical_conflicts": 0,
                "high_conflicts": 0,
                "medium_conflicts": 0
            },
            "manual_review_required": True,
            "fields": {},
            "discrepancies": {
                "critical": [],
                "high": [],
                "warnings": [
                    {
                        "severity": "HIGH",
                        "reason": str(
                            error
                        )
                    }
                ]
            }
        }

    digital_applicant_profile = dict(
        document_only_profile
    )

    digital_applicant_profile[
        "application"
    ] = {
        "application_id": (
            parsed_application_data.get(
                "application_id"
            )
        ),
        "user_declared_data": (
            parsed_application_data
        ),
        "consistency": (
            application_reconciliation
        )
    }

    verification = digital_applicant_profile.get(
        "verification"
    )

    if not isinstance(
        verification,
        dict
    ):

        verification = {}

        digital_applicant_profile[
            "verification"
        ] = verification

    verification[
        "application_consistency"
    ] = application_reconciliation

    application_consistency = (
        application_reconciliation.get(
            "application_consistency",
            {}
        )
        or {}
    )

    application_status = (
        application_reconciliation.get(
            "status",
            "NOT_ASSESSABLE"
        )
    )

    application_score = (
        application_consistency.get(
            "score"
        )
    )

    application_manual_review = bool(
        application_reconciliation.get(
            "manual_review_required",
            False
        )
    )

    document_overall = (
        verification.get(
            "overall",
            {}
        )
        or {}
    )

    document_status = (
        document_overall.get(
            "status",
            "NOT_ASSESSABLE"
        )
    )

    document_score = (
        document_overall.get(
            "consistency_score"
        )
    )

    critical_application_conflicts = (
        application_consistency.get(
            "critical_conflicts",
            0
        )
    )

    high_application_conflicts = (
        application_consistency.get(
            "high_conflicts",
            0
        )
    )

    critical_discrepancies = (
        cross_validation.get(
            "critical_discrepancies",
            0
        )
    )

    high_discrepancies = (
        cross_validation.get(
            "high_discrepancies",
            0
        )
    )

    reconciliation_status = (
        evidence_reconciliation.get(
            "status",
            "NOT_ASSESSABLE"
        )
    )

    if (
        critical_application_conflicts > 0
        or critical_discrepancies > 0
    ):

        final_profile_status = "BLOCKED"

        final_overall_status = "CRITICAL"

        final_indicator = "RED"

        final_manual_review = True

    elif (
        high_application_conflicts > 0
        or application_status == "REVIEW_REQUIRED"
        or document_status in {
            "WARNING",
            "CRITICAL"
        }
        or reconciliation_status in {
            "REVIEW",
            "INCONSISTENT"
        }
    ):

        final_profile_status = (
            "REVIEW_REQUIRED"
        )

        final_overall_status = "WARNING"

        final_indicator = "YELLOW"

        final_manual_review = True

    elif (
        application_status == "VERIFIED"
        and document_status == "PASS"
    ):

        final_profile_status = (
            "READY_FOR_RAG"
        )

        final_overall_status = "VERIFIED"

        final_indicator = "GREEN"

        final_manual_review = False

    else:

        final_profile_status = (
            "REVIEW_REQUIRED"
        )

        final_overall_status = "WARNING"

        final_indicator = "YELLOW"

        final_manual_review = (
            application_manual_review
        )

    combined_scores = []

    if isinstance(
        document_score,
        (int, float)
    ):

        combined_scores.append(
            float(
                document_score
            )
        )

    if isinstance(
        application_score,
        (int, float)
    ):

        combined_scores.append(
            float(
                application_score
            )
        )

    if combined_scores:

        final_score = round(
            sum(
                combined_scores
            ) / len(
                combined_scores
            ),
            2
        )

    else:

        final_score = None

    verification[
        "overall"
    ] = {
        "document_consistency_score": (
            document_score
        ),
        "application_consistency_score": (
            application_score
        ),
        "overall_score": final_score,
        "status": final_overall_status,
        "indicator": final_indicator,
        "manual_review_required": (
            final_manual_review
        )
    }

    digital_applicant_profile[
        "profile_status"
    ] = final_profile_status

    digital_applicant_profile[
        "loan_decision"
    ] = {
        "status": "NOT_EVALUATED",
        "reason": (
            "Loan eligibility is evaluated by "
            "the downstream RAG and loan policy engine."
        )
    }

    digital_applicant_profile[
        "rag"
    ] = {
        "status": (
            "READY"
            if final_profile_status
            == "READY_FOR_RAG"
            else "REVIEW_REQUIRED"
        ),
        "source_document_count": len(
            processed_documents
        ),
        "consistency_score": final_score,
        "profile_status": final_profile_status
    }

    consistency = (
        evidence_reconciliation.get(
            "consistency",
            {}
        )
        or {}
    )

    raw_score = consistency.get(
        "score"
    )

    consistency_score = (
        float(
            raw_score
        )
        if raw_score is not None
        else None
    )

    reconciliation_conflicts = (
        evidence_reconciliation.get(
            "conflicts",
            []
        )
        or []
    )

    application_status = (
        application_reconciliation.get(
            "status",
            "NOT_ASSESSABLE"
        )
    )

    if failed_documents:

        overall_status = "FAIL"

    elif (
        critical_discrepancies > 0
        or application_consistency.get(
            "critical_conflicts",
            0
        ) > 0
    ):

        overall_status = "REVIEW"

    elif (
        high_discrepancies > 0
        or application_consistency.get(
            "high_conflicts",
            0
        ) > 0
    ):

        overall_status = "REVIEW"

    elif reconciliation_status in {
        "REVIEW",
        "INCONSISTENT"
    }:

        overall_status = "REVIEW"

    elif review_documents:

        overall_status = "REVIEW"

    elif application_status == "REVIEW_REQUIRED":

        overall_status = "REVIEW"

    elif (
        consistency_summary.get(
            "manual_review_required",
            False
        )
    ):

        overall_status = "REVIEW"

    else:

        overall_status = "PASS"

    if failed_documents:

        validation_status = "FAIL"

    elif (
        review_documents
        or reconciliation_status in {
            "REVIEW",
            "INCONSISTENT"
        }
        or application_status == "REVIEW_REQUIRED"
        or application_consistency.get(
            "critical_conflicts",
            0
        ) > 0
        or application_consistency.get(
            "high_conflicts",
            0
        ) > 0
        or consistency_summary.get(
            "manual_review_required",
            False
        )
    ):

        validation_status = "REVIEW"

    else:

        validation_status = "PASS"

    return {
        "success": True,
        "application_data": (
            parsed_application_data
        ),
        "total_documents": len(
            results
        ),
        "overall_status": (
            overall_status
        ),
        "processing_summary": {
            "processed_documents": len(
                processed_documents
            ),
            "passed_documents": len(
                passed_documents
            ),
            "review_documents": len(
                review_documents
            ),
            "failed_documents": len(
                failed_documents
            )
        },
        "validation": {
            "status": validation_status,
            "total_documents": len(
                results
            ),
            "passed_documents": len(
                passed_documents
            ),
            "failed_documents": len(
                failed_documents
            ),
            "review_documents": len(
                review_documents
            )
        },
        "cross_validation": (
            cross_validation
        ),
        "evidence_reconciliation": {
            "status": (
                reconciliation_status
            ),
            "consistency_score": (
                consistency_score
            ),
            "consistency_status": (
                consistency.get(
                    "status"
                )
            ),
            "weighted_fields": (
                consistency.get(
                    "weighted_fields",
                    0
                )
            ),
            "comparable_fields": (
                consistency.get(
                    "comparable_fields",
                    0
                )
            ),
            "consistent_fields": (
                consistency.get(
                    "consistent_fields",
                    0
                )
            ),
            "review_fields": (
                consistency.get(
                    "review_fields",
                    0
                )
            ),
            "conflict_fields": (
                consistency.get(
                    "conflict_fields",
                    0
                )
            ),
            "single_source_fields": (
                consistency.get(
                    "single_source_fields",
                    0
                )
            ),
            "not_comparable_fields": (
                consistency.get(
                    "not_comparable_fields",
                    0
                )
            ),
            "conflicts": (
                reconciliation_conflicts
            ),
            "reconciled_data": (
                evidence_reconciliation.get(
                    "reconciled_data",
                    {}
                )
            ),
            "llm_reconciliation": (
                evidence_reconciliation.get(
                    "llm_reconciliation",
                    {
                        "used": False
                    }
                )
            )
        },
        "consistency_summary": (
            consistency_summary
        ),
        "application_consistency": (
            application_reconciliation
        ),
        "digital_applicant_profile": (
            digital_applicant_profile
        ),
        "documents": results
    }