from typing import Any, Dict, List, Optional


SECTION_WEIGHTS = {
    "identity": 0.30,
    "employment": 0.20,
    "income": 0.20,
    "banking": 0.15,
    "tax": 0.15,
    "business": 0.00,
    "agriculture": 0.00,
    "property": 0.00
}


CONSISTENCY_STATUS_SCORES = {
    "NORMALIZED_MATCH": 100.0,
    "MASKED_MATCH": 100.0,
    "CONSISTENT": 100.0,
    "RELATED_DIFFERENT_PERIOD": 100.0,
    "COMPARISON_NOT_APPLICABLE": 100.0,
    "SINGLE_SOURCE": 100.0,
    "UNRESOLVED_CONFLICT": 0.0,
    "NO_EVIDENCE": None
}


CRITICAL_FIELDS = {
    "identity.pan_number",
    "identity.aadhaar_number",
    "identity.name",
    "identity.date_of_birth",
    "identity.father_name",
    "banking.account_number"
}


HIGH_RISK_FIELDS = {
    "employment.employer",
    "employment.employee_id",
    "income.gross_income",
    "income.net_income",
    "income.tax_deducted",
    "tax.pan_number",
    "tax.gross_salary",
    "tax.taxable_income",
    "tax.tax_deducted"
}


def safe_dict(
    value: Any
) -> Dict[str, Any]:

    if isinstance(
        value,
        dict
    ):
        return value

    return {}


def safe_list(
    value: Any
) -> List[Any]:

    if isinstance(
        value,
        list
    ):
        return value

    return []


def clamp_score(
    value: Any
) -> float:

    try:

        value = float(
            value
        )

    except (
        ValueError,
        TypeError
    ):

        return 0.0

    return round(
        max(
            0.0,
            min(
                100.0,
                value
            )
        ),
        2
    )


def score_status(
    score: Optional[float]
) -> str:

    if score is None:

        return "NOT_ASSESSABLE"

    score = clamp_score(
        score
    )

    if score >= 90:

        return "PASS"

    if score >= 70:

        return "WARNING"

    return "CRITICAL"


def get_consistency_score(
    status: Optional[str]
) -> Optional[float]:

    if not status:

        return None

    return CONSISTENCY_STATUS_SCORES.get(
        str(
            status
        ).upper(),
        None
    )


def get_confidence_score(
    value: Any
) -> float:

    try:

        confidence = float(
            value
        )

    except (
        ValueError,
        TypeError
    ):

        confidence = 0.0

    if confidence <= 1.0:

        confidence *= 100.0

    return clamp_score(
        confidence
    )


def get_field_severity(
    field_key: str,
    status: Optional[str]
) -> Optional[str]:

    if status != "UNRESOLVED_CONFLICT":

        return None

    if field_key in CRITICAL_FIELDS:

        return "CRITICAL"

    if field_key in HIGH_RISK_FIELDS:

        return "HIGH"

    return "MEDIUM"


def get_reconciled_section(
    reconciled_data: Dict[str, Any],
    section: str
) -> Dict[str, Any]:

    return safe_dict(
        reconciled_data.get(
            section
        )
    )


def extract_sources(
    field_data: Dict[str, Any]
) -> List[str]:

    sources = []

    evidence = safe_list(
        field_data.get(
            "evidence"
        )
    )

    for item in evidence:

        item = safe_dict(
            item
        )

        source = (
            item.get(
                "original_file_name"
            )
            or item.get(
                "file_name"
            )
        )

        if (
            source
            and source not in sources
        ):

            sources.append(
                source
            )

    supporting_documents = safe_list(
        field_data.get(
            "supporting_documents"
        )
    )

    for source in supporting_documents:

        if (
            source
            and source not in sources
        ):

            sources.append(
                source
            )

    return sources


def get_verification_coverage(
    source_count: int
) -> Dict[str, Any]:

    if source_count <= 0:

        return {
            "score": 0.0,
            "status": "NOT_AVAILABLE",
            "label": "NO_SOURCE"
        }

    if source_count == 1:

        return {
            "score": 60.0,
            "status": "SINGLE_SOURCE",
            "label": "LIMITED"
        }

    if source_count == 2:

        return {
            "score": 90.0,
            "status": "MULTI_SOURCE",
            "label": "VERIFIED"
        }

    if source_count >= 3:

        return {
            "score": 100.0,
            "status": "MULTI_SOURCE",
            "label": "STRONGLY_VERIFIED"
        }

    return {
        "score": 0.0,
        "status": "NOT_AVAILABLE",
        "label": "NO_SOURCE"
    }


def build_field_profile(
    section: str,
    field: str,
    field_data: Dict[str, Any]
) -> Optional[Dict[str, Any]]:

    if not field_data:

        return None

    field_key = (
        f"{section}.{field}"
    )

    value = field_data.get(
        "value"
    )

    status = (
        field_data.get(
            "status"
        )
        or "NO_EVIDENCE"
    )

    consistency_score = (
        get_consistency_score(
            status
        )
    )

    confidence = get_confidence_score(
        field_data.get(
            "confidence",
            0.0
        )
    )

    sources = extract_sources(
        field_data
    )

    source_count = len(
        sources
    )

    coverage = get_verification_coverage(
        source_count
    )

    severity = get_field_severity(
        field_key,
        status
    )

    if consistency_score is None:

        indicator = "GRAY"

    elif status == "UNRESOLVED_CONFLICT":

        indicator = "RED"

    elif status == "SINGLE_SOURCE":

        indicator = "YELLOW"

    elif consistency_score >= 90:

        indicator = "GREEN"

    elif consistency_score >= 70:

        indicator = "YELLOW"

    else:

        indicator = "RED"

    if status in {
        "NORMALIZED_MATCH",
        "MASKED_MATCH",
        "CONSISTENT"
    }:

        verification_label = "VERIFIED"

    elif status == (
        "RELATED_DIFFERENT_PERIOD"
    ):

        verification_label = (
            "PERIOD_VALIDATED"
        )

    elif status == (
        "COMPARISON_NOT_APPLICABLE"
    ):

        verification_label = (
            "NOT_DIRECTLY_COMPARABLE"
        )

    elif status == "SINGLE_SOURCE":

        verification_label = (
            "SINGLE_SOURCE"
        )

    elif status == (
        "UNRESOLVED_CONFLICT"
    ):

        verification_label = (
            "CONFLICT"
        )

    else:

        verification_label = (
            "NOT_VERIFIED"
        )

    return {
        "value": value,

        "consistency": {
            "score": consistency_score,
            "status": status,
            "indicator": indicator
        },

        "verification": {
            "status": verification_label,
            "coverage_score": (
                coverage["score"]
            ),
            "coverage_status": (
                coverage["status"]
            ),
            "coverage_label": (
                coverage["label"]
            ),
            "source_count": source_count,
            "sources": sources
        },

        "confidence": confidence,

        "severity": severity,

        "reason": field_data.get(
            "reason"
        )
    }


def calculate_section_consistency(
    section: str,
    section_data: Dict[str, Any]
) -> Dict[str, Any]:

    scores = []

    confidence_values = []

    verified_fields = 0

    single_source_fields = 0

    period_fields = 0

    conflict_fields = 0

    critical_fields = 0

    high_fields = 0

    warning_fields = 0

    coverage_scores = []

    field_count = 0

    for field, field_data in (
        section_data.items()
    ):

        profile = build_field_profile(
            section,
            field,
            field_data
        )

        if profile is None:

            continue

        field_count += 1

        consistency = profile[
            "consistency"
        ]

        consistency_score = (
            consistency.get(
                "score"
            )
        )

        status = consistency.get(
            "status"
        )

        if consistency_score is not None:

            scores.append(
                consistency_score
            )

        confidence_values.append(
            profile.get(
                "confidence",
                0.0
            )
        )

        coverage_scores.append(
            profile[
                "verification"
            ].get(
                "coverage_score",
                0.0
            )
        )

        if status in {
            "NORMALIZED_MATCH",
            "MASKED_MATCH",
            "CONSISTENT"
        }:

            verified_fields += 1

        elif status == "SINGLE_SOURCE":

            single_source_fields += 1

        elif status in {
            "RELATED_DIFFERENT_PERIOD",
            "COMPARISON_NOT_APPLICABLE"
        }:

            period_fields += 1

        elif status == (
            "UNRESOLVED_CONFLICT"
        ):

            conflict_fields += 1

            severity = profile.get(
                "severity"
            )

            if severity == "CRITICAL":

                critical_fields += 1

            elif severity == "HIGH":

                high_fields += 1

            else:

                warning_fields += 1

    if not scores:

        consistency_score = None

    else:

        consistency_score = (
            sum(scores)
            / len(scores)
        )

    if coverage_scores:

        coverage_score = (
            sum(coverage_scores)
            / len(coverage_scores)
        )

    else:

        coverage_score = None

    if confidence_values:

        average_confidence = (
            sum(confidence_values)
            / len(confidence_values)
        )

    else:

        average_confidence = None

    if critical_fields > 0:

        section_status = "CRITICAL"

        indicator = "RED"

    elif (
        high_fields > 0
        or warning_fields > 0
    ):

        section_status = "WARNING"

        indicator = "YELLOW"

    elif (
        consistency_score is not None
        and consistency_score >= 90
    ):

        section_status = "PASS"

        indicator = "GREEN"

    elif consistency_score is not None:

        section_status = "WARNING"

        indicator = "YELLOW"

    else:

        section_status = "NOT_ASSESSABLE"

        indicator = "GRAY"

    if single_source_fields > 0:

        verification_status = (
            "LIMITED_COVERAGE"
        )

    elif field_count > 0:

        verification_status = (
            "MULTI_SOURCE_VERIFIED"
        )

    else:

        verification_status = (
            "NOT_AVAILABLE"
        )

    return {
        "consistency_score": (
            round(
                consistency_score,
                2
            )
            if consistency_score is not None
            else None
        ),

        "consistency_status": (
            section_status
        ),

        "indicator": indicator,

        "verification_coverage_score": (
            round(
                coverage_score,
                2
            )
            if coverage_score is not None
            else None
        ),

        "verification_coverage_status": (
            verification_status
        ),

        "average_confidence": (
            round(
                average_confidence,
                2
            )
            if average_confidence is not None
            else None
        ),

        "field_count": field_count,

        "verified_fields": verified_fields,

        "single_source_fields": (
            single_source_fields
        ),

        "period_fields": period_fields,

        "conflict_fields": conflict_fields,

        "critical_fields": critical_fields,

        "high_fields": high_fields,

        "warning_fields": warning_fields
    }


def build_section_profile(
    section: str,
    reconciled_data: Dict[str, Any]
) -> Dict[str, Any]:

    section_data = (
        get_reconciled_section(
            reconciled_data,
            section
        )
    )

    fields = {}

    for field, field_data in (
        section_data.items()
    ):

        profile = build_field_profile(
            section,
            field,
            field_data
        )

        if profile is not None:

            fields[field] = profile

    section_scores = (
        calculate_section_consistency(
            section,
            section_data
        )
    )

    return {
        **section_scores,
        "fields": fields
    }


def calculate_validation_score(
    validation: Dict[str, Any]
) -> float:

    validation = safe_dict(
        validation
    )

    total_checks = validation.get(
        "total_checks",
        0
    )

    passed_checks = validation.get(
        "passed_checks",
        0
    )

    failed_checks = validation.get(
        "failed_checks",
        0
    )

    try:

        total_checks = int(
            total_checks
        )

        passed_checks = int(
            passed_checks
        )

        failed_checks = int(
            failed_checks
        )

    except (
        ValueError,
        TypeError
    ):

        return 0.0

    if total_checks > 0:

        return clamp_score(
            (
                passed_checks
                / total_checks
            ) * 100
        )

    if (
        failed_checks == 0
        and validation.get(
            "validation_status"
        ) == "PASS"
    ):

        return 100.0

    return 0.0


def calculate_ocr_score(
    document: Dict[str, Any]
) -> Optional[float]:

    document_data = safe_dict(
        document.get(
            "document_data"
        )
    )

    ocr = safe_dict(
        document_data.get(
            "ocr"
        )
    )

    words = safe_list(
        ocr.get(
            "words"
        )
    )

    confidences = []

    for word in words:

        word = safe_dict(
            word
        )

        confidence = word.get(
            "confidence"
        )

        try:

            confidence = float(
                confidence
            )

        except (
            ValueError,
            TypeError
        ):

            continue

        if confidence > 1:

            confidence /= 100.0

        if (
            0.0
            <= confidence
            <= 1.0
        ):

            confidences.append(
                confidence
            )

    if not confidences:

        return None

    return clamp_score(
        (
            sum(confidences)
            / len(confidences)
        ) * 100
    )


def calculate_extraction_score(
    document: Dict[str, Any]
) -> float:

    structured_data = safe_dict(
        document.get(
            "structured_data"
        )
    )

    understanding = safe_dict(
        structured_data.get(
            "document_understanding"
        )
    )

    return get_confidence_score(
        understanding.get(
            "confidence",
            0.0
        )
    )


def calculate_document_score(
    document: Dict[str, Any]
) -> Dict[str, Any]:

    validation_score = (
        calculate_validation_score(
            document.get(
                "validation",
                {}
            )
        )
    )

    extraction_score = (
        calculate_extraction_score(
            document
        )
    )

    ocr_score = (
        calculate_ocr_score(
            document
        )
    )

    processing_status = (
        document.get(
            "processing_status"
        )
    )

    if ocr_score is None:

        document_score = (
            extraction_score * 0.35
            + validation_score * 0.65
        )

    else:

        document_score = (
            ocr_score * 0.20
            + extraction_score * 0.30
            + validation_score * 0.50
        )

    if processing_status == "FAILED":

        document_score = min(
            document_score,
            40.0
        )

    elif processing_status == "REVIEW":

        document_score = min(
            document_score,
            69.0
        )

    document_status = score_status(
        document_score
    )

    return {
        "score": round(
            document_score,
            2
        ),
        "status": document_status,
        "indicator": (
            "GREEN"
            if document_status == "PASS"
            else
            "YELLOW"
            if document_status == "WARNING"
            else
            "RED"
            if document_status == "CRITICAL"
            else
            "GRAY"
        ),
        "ocr_score": (
            round(
                ocr_score,
                2
            )
            if ocr_score is not None
            else None
        ),
        "extraction_score": round(
            extraction_score,
            2
        ),
        "validation_score": round(
            validation_score,
            2
        ),
        "processing_status": (
            processing_status
        )
    }


def build_document_profiles(
    documents: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:

    profiles = []

    for document in documents:

        structured_data = safe_dict(
            document.get(
                "structured_data"
            )
        )

        understanding = safe_dict(
            structured_data.get(
                "document_understanding"
            )
        )

        document_score = (
            calculate_document_score(
                document
            )
        )

        profiles.append(
            {
                "file_name": (
                    document.get(
                        "original_file_name"
                    )
                    or document.get(
                        "file_name"
                    )
                ),

                "document_type": (
                    document.get(
                        "document_type"
                    )
                    or understanding.get(
                        "subtype"
                    )
                ),

                "document_category": (
                    document.get(
                        "document_category"
                    )
                    or understanding.get(
                        "category"
                    )
                ),

                "score": document_score[
                    "score"
                ],

                "status": document_score[
                    "status"
                ],

                "indicator": document_score[
                    "indicator"
                ],

                "quality": {
                    "ocr_score": document_score[
                        "ocr_score"
                    ],

                    "extraction_score": (
                        document_score[
                            "extraction_score"
                        ]
                    ),

                    "validation_score": (
                        document_score[
                            "validation_score"
                        ]
                    ),

                    "processing_status": (
                        document_score[
                            "processing_status"
                        ]
                    )
                }
            }
        )

    return profiles


def calculate_overall_consistency(
    section_profiles: Dict[str, Any],
    evidence_reconciliation: Dict[str, Any]
) -> Dict[str, Any]:

    consistency = safe_dict(
        evidence_reconciliation.get(
            "consistency"
        )
    )

    reconciliation_score = (
        consistency.get(
            "score"
        )
    )

    conflict_fields = (
        consistency.get(
            "conflict_fields",
            0
        )
    )

    review_fields = (
        consistency.get(
            "review_fields",
            0
        )
    )

    critical_section = False
    high_section = False
    warning_section = False

    weighted_score = 0.0
    total_weight = 0.0

    for section, weight in (
        SECTION_WEIGHTS.items()
    ):

        if weight <= 0:

            continue

        profile = safe_dict(
            section_profiles.get(
                section
            )
        )

        score = profile.get(
            "consistency_score"
        )

        status = profile.get(
            "consistency_status"
        )

        if status == "CRITICAL":

            critical_section = True

        elif (
            profile.get(
                "high_fields",
                0
            ) > 0
        ):

            high_section = True

        elif status == "WARNING":

            warning_section = True

        if score is None:

            continue

        weighted_score += (
            float(score)
            * weight
        )

        total_weight += weight

    if (
        reconciliation_score is not None
        and conflict_fields == 0
        and review_fields == 0
    ):

        overall_score = clamp_score(
            reconciliation_score
        )

    elif total_weight > 0:

        overall_score = clamp_score(
            weighted_score
            / total_weight
        )

    else:

        overall_score = None

    if critical_section:

        overall_status = "CRITICAL"

        indicator = "RED"

    elif (
        high_section
        or conflict_fields > 0
        or review_fields > 0
    ):

        overall_status = "WARNING"

        indicator = "YELLOW"

    elif overall_score is not None:

        overall_status = score_status(
            overall_score
        )

        indicator = (
            "GREEN"
            if overall_status == "PASS"
            else
            "YELLOW"
            if overall_status == "WARNING"
            else
            "RED"
        )

    else:

        overall_status = (
            "NOT_ASSESSABLE"
        )

        indicator = "GRAY"

    return {
        "score": overall_score,
        "status": overall_status,
        "indicator": indicator,

        "conflict_fields": (
            conflict_fields
        ),

        "review_fields": (
            review_fields
        ),

        "weighted_section_score": (
            round(
                weighted_score
                / total_weight,
                2
            )
            if total_weight > 0
            else None
        )
    }


def collect_flags(
    section_profiles: Dict[str, Any],
    document_profiles: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:

    critical_flags = []

    warnings = []

    for section, section_profile in (
        section_profiles.items()
    ):

        fields = safe_dict(
            section_profile.get(
                "fields"
            )
        )

        for field, field_profile in (
            fields.items()
        ):

            field_key = (
                f"{section}.{field}"
            )

            consistency = safe_dict(
                field_profile.get(
                    "consistency"
                )
            )

            verification = safe_dict(
                field_profile.get(
                    "verification"
                )
            )

            status = consistency.get(
                "status"
            )

            severity = (
                field_profile.get(
                    "severity"
                )
            )

            sources = verification.get(
                "sources",
                []
            )

            if status == (
                "UNRESOLVED_CONFLICT"
            ):

                flag = {
                    "field": field_key,
                    "severity": (
                        severity
                        or "MEDIUM"
                    ),
                    "value": field_profile.get(
                        "value"
                    ),
                    "status": status,
                    "reason": field_profile.get(
                        "reason"
                    ),
                    "sources": sources
                }

                if severity in {
                    "CRITICAL",
                    "HIGH"
                }:

                    critical_flags.append(
                        flag
                    )

                else:

                    warnings.append(
                        flag
                    )

            elif status == (
                "SINGLE_SOURCE"
            ):

                warnings.append(
                    {
                        "field": field_key,

                        "severity": "INFO",

                        "value": field_profile.get(
                            "value"
                        ),

                        "status": (
                            "SINGLE_SOURCE"
                        ),

                        "reason": (
                            "No contradiction was "
                            "detected, but the field "
                            "is supported by one "
                            "document only."
                        ),

                        "sources": sources
                    }
                )

    for document in document_profiles:

        status = document.get(
            "status"
        )

        if status == "CRITICAL":

            critical_flags.append(
                {
                    "field": (
                        "document."
                        f"{document.get('file_name')}"
                    ),
                    "severity": "CRITICAL",
                    "value": None,
                    "status": "CRITICAL",
                    "reason": (
                        "Document quality or "
                        "processing score is "
                        "critically low."
                    ),
                    "sources": [
                        document.get(
                            "file_name"
                        )
                    ]
                }
            )

        elif status == "WARNING":

            warnings.append(
                {
                    "field": (
                        "document."
                        f"{document.get('file_name')}"
                    ),
                    "severity": "WARNING",
                    "value": None,
                    "status": "WARNING",
                    "reason": (
                        "Document quality or "
                        "processing requires review."
                    ),
                    "sources": [
                        document.get(
                            "file_name"
                        )
                    ]
                }
            )

    return {
        "critical_flags": critical_flags,
        "warnings": warnings
    }


def build_digital_applicant_profile(
    documents: List[Dict[str, Any]],
    cross_validation: Dict[str, Any],
    evidence_reconciliation: Dict[str, Any],
    consistency_summary: Dict[str, Any]
) -> Dict[str, Any]:

    documents = safe_list(
        documents
    )

    cross_validation = safe_dict(
        cross_validation
    )

    evidence_reconciliation = safe_dict(
        evidence_reconciliation
    )

    consistency_summary = safe_dict(
        consistency_summary
    )

    reconciled_data = safe_dict(
        evidence_reconciliation.get(
            "reconciled_data"
        )
    )

    section_profiles = {}

    for section in [
        "identity",
        "employment",
        "income",
        "banking",
        "tax",
        "business",
        "agriculture",
        "property"
    ]:

        section_profiles[
            section
        ] = build_section_profile(
            section,
            reconciled_data
        )

    document_profiles = (
        build_document_profiles(
            documents
        )
    )

    overall_consistency = (
        calculate_overall_consistency(
            section_profiles,
            evidence_reconciliation
        )
    )

    flags = collect_flags(
        section_profiles,
        document_profiles
    )

    cross_status = (
        cross_validation.get(
            "status"
        )
    )

    total_discrepancies = (
        cross_validation.get(
            "total_discrepancies",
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
            "status"
        )
    )

    reconciliation_consistency = (
        safe_dict(
            evidence_reconciliation.get(
                "consistency"
            )
        )
    )

    reconciliation_score = (
        reconciliation_consistency.get(
            "score"
        )
    )

    real_summary_discrepancies = (
        safe_list(
            consistency_summary.get(
                "key_discrepancies",
                []
            )
        )
    )

    deterministic_critical_issue = (
        critical_discrepancies > 0
        or bool(
            flags[
                "critical_flags"
            ]
        )
    )

    deterministic_warning_issue = (
        high_discrepancies > 0
        or (
            reconciliation_status
            in {
                "REVIEW",
                "INCONSISTENT"
            }
        )
        or bool(
            real_summary_discrepancies
        )
    )

    if deterministic_critical_issue:

        profile_status = "CRITICAL"

        profile_ready_status = "BLOCKED"

        manual_review_required = True

    elif deterministic_warning_issue:

        profile_status = "WARNING"

        profile_ready_status = (
            "REVIEW_REQUIRED"
        )

        manual_review_required = True

    elif (
        cross_status
        not in {
            None,
            "PASS",
            "CONSISTENT"
        }
    ):

        profile_status = "WARNING"

        profile_ready_status = (
            "REVIEW_REQUIRED"
        )

        manual_review_required = True

    else:

        profile_status = "VERIFIED"

        profile_ready_status = (
            "READY_FOR_RAG"
        )

        manual_review_required = False

    source_document_count = len(
        document_profiles
    )

    verified_documents = len(
        [
            document
            for document in document_profiles
            if document.get(
                "status"
            ) == "PASS"
        ]
    )

    warning_documents = len(
        [
            document
            for document in document_profiles
            if document.get(
                "status"
            ) == "WARNING"
        ]
    )

    critical_documents = len(
        [
            document
            for document in document_profiles
            if document.get(
                "status"
            ) == "CRITICAL"
        ]
    )

    return {
        "profile_version": "2.0",

        "profile_status": (
            profile_ready_status
        ),

        "verification": {
            "overall": {
                "consistency_score": (
                    overall_consistency.get(
                        "score"
                    )
                ),

                "status": (
                    overall_consistency.get(
                        "status"
                    )
                ),

                "indicator": (
                    overall_consistency.get(
                        "indicator"
                    )
                ),

                "manual_review_required": (
                    manual_review_required
                )
            },

            "section_scores": {
                section: {
                    "consistency_score": (
                        profile.get(
                            "consistency_score"
                        )
                    ),

                    "consistency_status": (
                        profile.get(
                            "consistency_status"
                        )
                    ),

                    "indicator": (
                        profile.get(
                            "indicator"
                        )
                    ),

                    "verification_coverage_score": (
                        profile.get(
                            "verification_coverage_score"
                        )
                    ),

                    "verification_coverage_status": (
                        profile.get(
                            "verification_coverage_status"
                        )
                    ),

                    "average_confidence": (
                        profile.get(
                            "average_confidence"
                        )
                    ),

                    "field_count": (
                        profile.get(
                            "field_count",
                            0
                        )
                    ),

                    "verified_fields": (
                        profile.get(
                            "verified_fields",
                            0
                        )
                    ),

                    "single_source_fields": (
                        profile.get(
                            "single_source_fields",
                            0
                        )
                    ),

                    "period_fields": (
                        profile.get(
                            "period_fields",
                            0
                        )
                    ),

                    "conflict_fields": (
                        profile.get(
                            "conflict_fields",
                            0
                        )
                    ),

                    "critical_fields": (
                        profile.get(
                            "critical_fields",
                            0
                        )
                    ),

                    "high_fields": (
                        profile.get(
                            "high_fields",
                            0
                        )
                    )
                }

                for section, profile in (
                    section_profiles.items()
                )
            },

            "cross_validation": {
                "status": cross_status,

                "total_discrepancies": (
                    total_discrepancies
                ),

                "critical_discrepancies": (
                    critical_discrepancies
                ),

                "high_discrepancies": (
                    high_discrepancies
                ),

                "medium_discrepancies": (
                    cross_validation.get(
                        "medium_discrepancies",
                        0
                    )
                )
            },

            "evidence_reconciliation": {
                "status": (
                    reconciliation_status
                ),

                "score": (
                    reconciliation_score
                ),

                "comparable_fields": (
                    reconciliation_consistency.get(
                        "comparable_fields",
                        0
                    )
                ),

                "consistent_fields": (
                    reconciliation_consistency.get(
                        "consistent_fields",
                        0
                    )
                ),

                "review_fields": (
                    reconciliation_consistency.get(
                        "review_fields",
                        0
                    )
                ),

                "conflict_fields": (
                    reconciliation_consistency.get(
                        "conflict_fields",
                        0
                    )
                ),

                "single_source_fields": (
                    reconciliation_consistency.get(
                        "single_source_fields",
                        0
                    )
                ),

                "not_comparable_fields": (
                    reconciliation_consistency.get(
                        "not_comparable_fields",
                        0
                    )
                )
            },

            "critical_flags": (
                flags[
                    "critical_flags"
                ]
            ),

            "warnings": (
                flags[
                    "warnings"
                ]
            )
        },

        "applicant": (
            section_profiles[
                "identity"
            ]
        ),

        "employment": (
            section_profiles[
                "employment"
            ]
        ),

        "income": (
            section_profiles[
                "income"
            ]
        ),

        "banking": (
            section_profiles[
                "banking"
            ]
        ),

        "tax": (
            section_profiles[
                "tax"
            ]
        ),

        "business": (
            section_profiles[
                "business"
            ]
        ),

        "agriculture": (
            section_profiles[
                "agriculture"
            ]
        ),

        "property": (
            section_profiles[
                "property"
            ]
        ),

        "documents": {
            "total_documents": (
                source_document_count
            ),

            "verified_documents": (
                verified_documents
            ),

            "warning_documents": (
                warning_documents
            ),

            "critical_documents": (
                critical_documents
            ),

            "profiles": (
                document_profiles
            )
        },

        "consistency_summary": {
            "summary": consistency_summary.get(
                "summary"
            ),

            "explanation": (
                consistency_summary.get(
                    "consistency_explanation"
                )
            ),

            "risk_level": (
                consistency_summary.get(
                    "risk_level"
                )
            ),

            "manual_review_required": (
                consistency_summary.get(
                    "manual_review_required",
                    False
                )
            ),

            "key_consistent_evidence": (
                consistency_summary.get(
                    "key_consistent_evidence",
                    []
                )
            ),

            "key_discrepancies": (
                consistency_summary.get(
                    "key_discrepancies",
                    []
                )
            ),

            "period_differences": (
                consistency_summary.get(
                    "period_differences",
                    []
                )
            )
        },

        "loan_decision": {
            "status": "NOT_EVALUATED",

            "reason": (
                "Loan eligibility is evaluated by "
                "the downstream RAG and loan policy engine."
            )
        },

        "rag": {
            "status": (
                "READY"
                if profile_ready_status
                == "READY_FOR_RAG"
                else "REVIEW_REQUIRED"
            ),

            "source_document_count": (
                source_document_count
            ),

            "consistency_score": (
                overall_consistency.get(
                    "score"
                )
            ),

            "profile_status": (
                profile_ready_status
            )
        }
    }