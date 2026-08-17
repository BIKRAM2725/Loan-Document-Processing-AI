import re
from datetime import datetime
from typing import Any, Dict, List, Optional


DOCUMENT_FIELD_MAP = {
    "full_name": [
        "applicant.name",
        "identity.name"
    ],
    "date_of_birth": [
        "applicant.date_of_birth",
        "identity.date_of_birth"
    ],
    "father_name": [
        "applicant.father_name",
        "identity.father_name"
    ],
    "mother_name": [
        "applicant.mother_name",
        "identity.mother_name"
    ],
    "pan_number": [
        "applicant.pan_number",
        "identity.pan_number",
        "tax.pan_number"
    ],
    "aadhaar_number": [
        "applicant.aadhaar_number",
        "identity.aadhaar_number"
    ],
    "address": [
        "applicant.address",
        "identity.address"
    ],
    "occupation": [
        "employment.designation",
        "employment.occupation"
    ],
    "employer": [
        "employment.employer"
    ],
    "designation": [
        "employment.designation"
    ],
    "employment_type": [
        "employment.employment_type"
    ],
    "employee_id": [
        "employment.employee_id"
    ],
    "joining_date": [
        "employment.joining_date"
    ],
    "monthly_income": [
        "income.monthly_income"
    ],
    "gross_monthly_income": [
        "income.monthly_income",
        "income.gross_income"
    ],
    "annual_income": [
        "income.annual_income",
        "tax.gross_salary"
    ],
    "gross_income": [
        "income.gross_income",
        "tax.gross_salary"
    ],
    "net_income": [
        "income.net_income"
    ],
    "tax_deducted": [
        "income.tax_deducted",
        "tax.tax_deducted"
    ],
    "bank_name": [
        "banking.bank_name"
    ],
    "account_number": [
        "banking.account_number"
    ],
    "account_type": [
        "banking.account_type"
    ],
    "currency": [
        "banking.currency"
    ],
    "average_balance": [
        "banking.average_balance"
    ]
}


APPLICATION_ONLY_FIELDS = {
    "loan_amount",
    "loan_type",
    "loan_tenure_months",
    "loan_purpose",
    "preferred_emi",
    "repayment_mode",
    "requested_disbursement_date"
}


EXACT_IDENTIFIER_FIELDS = {
    "pan_number",
    "aadhaar_number",
    "account_number",
    "employee_id"
}


DATE_FIELDS = {
    "date_of_birth",
    "joining_date"
}


NUMERIC_FIELDS = {
    "monthly_income",
    "gross_monthly_income",
    "annual_income",
    "gross_income",
    "net_income",
    "tax_deducted",
    "average_balance",
    "loan_amount",
    "preferred_emi",
    "loan_tenure_months"
}


SEMANTIC_FIELDS = {
    "occupation",
    "employer",
    "designation",
    "employment_type",
    "account_type"
}


CRITICAL_FIELDS = {
    "full_name",
    "date_of_birth",
    "pan_number",
    "aadhaar_number",
    "father_name",
    "account_number"
}


HIGH_RISK_FIELDS = {
    "employer",
    "designation",
    "occupation",
    "monthly_income",
    "gross_monthly_income",
    "annual_income",
    "gross_income",
    "net_income",
    "tax_deducted",
    "employee_id"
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


def clean_string(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(
        value
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    value = value.strip()

    if not value:
        return None

    return value


def normalize_text(
    value: Any
) -> Optional[str]:

    value = clean_string(
        value
    )

    if value is None:
        return None

    value = value.lower()

    value = value.replace(
        "&",
        "and"
    )

    value = re.sub(
        r"[^a-z0-9]+",
        "",
        value
    )

    return value


def normalize_identifier(
    value: Any
) -> Optional[str]:

    value = clean_string(
        value
    )

    if value is None:
        return None

    return re.sub(
        r"[^a-zA-Z0-9]",
        "",
        value
    ).upper()


def normalize_pan(
    value: Any
) -> Optional[str]:

    return normalize_identifier(
        value
    )


def normalize_aadhaar(
    value: Any
) -> Optional[str]:

    value = clean_string(
        value
    )

    if value is None:
        return None

    return re.sub(
        r"\D",
        "",
        value
    )


def normalize_account(
    value: Any
) -> Optional[str]:

    value = clean_string(
        value
    )

    if value is None:
        return None

    return re.sub(
        r"[^0-9Xx*]",
        "",
        value
    ).upper()


def normalize_number(
    value: Any
) -> Optional[float]:

    if value is None:
        return None

    if isinstance(
        value,
        bool
    ):
        return None

    if isinstance(
        value,
        (int, float)
    ):

        return float(
            value
        )

    cleaned = (
        str(
            value
        )
        .replace(
            ",",
            ""
        )
        .replace(
            "₹",
            ""
        )
        .replace(
            "Rs.",
            ""
        )
        .replace(
            "Rs",
            ""
        )
        .strip()
    )

    try:

        return float(
            cleaned
        )

    except (
        ValueError,
        TypeError
    ):

        return None


def normalize_date(
    value: Any
) -> Optional[str]:

    value = clean_string(
        value
    )

    if value is None:
        return None

    formats = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%d/%m/%y",
        "%d-%b-%Y",
        "%d-%B-%Y"
    ]

    for fmt in formats:

        try:

            parsed = datetime.strptime(
                value,
                fmt
            )

            return parsed.strftime(
                "%Y-%m-%d"
            )

        except ValueError:

            continue

    return value


def get_nested_value(
    data: Dict[str, Any],
    path: str
) -> Any:

    current = data

    for part in path.split(
        "."
    ):

        if not isinstance(
            current,
            dict
        ):

            return None

        if part not in current:

            return None

        current = current[
            part
        ]

    if isinstance(
        current,
        dict
    ) and "value" in current:

        return current.get(
            "value"
        )

    return current


def find_document_value(
    document_profile: Dict[str, Any],
    field: str
) -> Dict[str, Any]:

    possible_paths = (
        DOCUMENT_FIELD_MAP.get(
            field,
            []
        )
    )

    for path in possible_paths:

        value = get_nested_value(
            document_profile,
            path
        )

        if value is None:
            continue

        if value == "":
            continue

        parts = path.split(
            "."
        )

        section = (
            parts[0]
            if len(parts) > 0
            else None
        )

        document_field = (
            parts[-1]
            if parts
            else None
        )

        return {
            "found": True,
            "value": value,
            "path": path,
            "section": section,
            "field": document_field
        }

    return {
        "found": False,
        "value": None,
        "path": None,
        "section": None,
        "field": None
    }


def get_source_information(
    document_profile: Dict[str, Any],
    field_path: str
) -> Dict[str, Any]:

    parts = field_path.split(
        "."
    )

    if len(parts) < 2:
        return {}

    section = parts[0]
    field = parts[-1]

    section_data = safe_dict(
        document_profile.get(
            section
        )
    )

    field_data = safe_dict(
        section_data.get(
            "fields"
        )
    ).get(
        field,
        {}
    )

    field_data = safe_dict(
        field_data
    )

    verification = safe_dict(
        field_data.get(
            "verification"
        )
    )

    consistency = safe_dict(
        field_data.get(
            "consistency"
        )
    )

    return {
        "source_count": verification.get(
            "source_count",
            0
        ),
        "sources": safe_list(
            verification.get(
                "sources",
                []
            )
        ),
        "document_consistency_status": (
            consistency.get(
                "status"
            )
        ),
        "document_consistency_score": (
            consistency.get(
                "score"
            )
        ),
        "document_confidence": (
            field_data.get(
                "confidence"
            )
        )
    }


def masked_value_matches(
    user_value: Any,
    document_value: Any
) -> bool:

    user_account = normalize_account(
        user_value
    )

    document_account = normalize_account(
        document_value
    )

    if not user_account or not document_account:
        return False

    if len(
        user_account
    ) != len(
        document_account
    ):
        return False

    for user_char, document_char in zip(
        user_account,
        document_account
    ):

        if user_char in {
            "X",
            "*"
        }:

            continue

        if document_char in {
            "X",
            "*"
        }:

            continue

        if user_char != document_char:

            return False

    return True


def compare_exact_identifier(
    user_value: Any,
    document_value: Any,
    field: str
) -> Dict[str, Any]:

    if field == "pan_number":

        user_normalized = normalize_pan(
            user_value
        )

        document_normalized = normalize_pan(
            document_value
        )

    elif field == "aadhaar_number":

        user_normalized = normalize_aadhaar(
            user_value
        )

        document_normalized = normalize_aadhaar(
            document_value
        )

    elif field == "account_number":

        if masked_value_matches(
            user_value,
            document_value
        ):

            return {
                "status": "MASKED_MATCH",
                "score": 100.0,
                "reason": (
                    "User-entered and document "
                    "account numbers are compatible "
                    "including masked digits."
                )
            }

        user_normalized = normalize_account(
            user_value
        )

        document_normalized = normalize_account(
            document_value
        )

    else:

        user_normalized = normalize_identifier(
            user_value
        )

        document_normalized = normalize_identifier(
            document_value
        )

    if not user_normalized or not document_normalized:

        return {
            "status": "NOT_ASSESSABLE",
            "score": None,
            "reason": (
                "Identifier could not be normalized."
            )
        }

    if (
        user_normalized
        == document_normalized
    ):

        return {
            "status": "NORMALIZED_MATCH",
            "score": 100.0,
            "reason": (
                "Identifier values match after "
                "normalization."
            )
        }

    return {
        "status": "UNRESOLVED_CONFLICT",
        "score": 0.0,
        "reason": (
            "User-entered identifier differs "
            "from document evidence."
        )
    }


def compare_dates(
    user_value: Any,
    document_value: Any
) -> Dict[str, Any]:

    user_date = normalize_date(
        user_value
    )

    document_date = normalize_date(
        document_value
    )

    if (
        not user_date
        or not document_date
    ):

        return {
            "status": "NOT_ASSESSABLE",
            "score": None,
            "reason": (
                "Date could not be normalized."
            )
        }

    if user_date == document_date:

        return {
            "status": "NORMALIZED_MATCH",
            "score": 100.0,
            "reason": (
                "Date values represent the same "
                "calendar date."
            )
        }

    return {
        "status": "UNRESOLVED_CONFLICT",
        "score": 0.0,
        "reason": (
            "User-entered date differs from "
            "document evidence."
        )
    }


def compare_numbers(
    user_value: Any,
    document_value: Any,
    field: str
) -> Dict[str, Any]:

    user_number = normalize_number(
        user_value
    )

    document_number = normalize_number(
        document_value
    )

    if (
        user_number is None
        or document_number is None
    ):

        return {
            "status": "NOT_ASSESSABLE",
            "score": None,
            "reason": (
                "Numeric value could not be normalized."
            )
        }

    tolerance = max(
        1.0,
        abs(
            document_number
        ) * 0.005
    )

    if abs(
        user_number
        - document_number
    ) <= tolerance:

        return {
            "status": "NORMALIZED_MATCH",
            "score": 100.0,
            "reason": (
                "Numeric values match within "
                "the allowed tolerance."
            )
        }

    if field in {
        "annual_income",
        "gross_income"
    }:

        return {
            "status": "FINANCIAL_DIFFERENCE",
            "score": 50.0,
            "reason": (
                "The user-entered financial value "
                "differs from the document value. "
                "The difference may require period "
                "or financial-context analysis."
            )
        }

    return {
        "status": "UNRESOLVED_CONFLICT",
        "score": 0.0,
        "reason": (
            "User-entered numeric value differs "
            "from document evidence."
        )
    }


def compare_text(
    user_value: Any,
    document_value: Any
) -> Dict[str, Any]:

    user_normalized = normalize_text(
        user_value
    )

    document_normalized = normalize_text(
        document_value
    )

    if (
        not user_normalized
        or not document_normalized
    ):

        return {
            "status": "NOT_ASSESSABLE",
            "score": None,
            "reason": (
                "Text value could not be normalized."
            )
        }

    if user_normalized == document_normalized:

        return {
            "status": "NORMALIZED_MATCH",
            "score": 100.0,
            "reason": (
                "Text values match after "
                "normalization."
            )
        }

    return {
        "status": "UNRESOLVED_CONFLICT",
        "score": 0.0,
        "reason": (
            "User-entered text differs from "
            "document evidence."
        )
    }


def determine_severity(
    field: str,
    status: str
) -> Optional[str]:

    if status != "UNRESOLVED_CONFLICT":

        return None

    if field in CRITICAL_FIELDS:

        return "CRITICAL"

    if field in HIGH_RISK_FIELDS:

        return "HIGH"

    return "MEDIUM"


def compare_field(
    field: str,
    user_value: Any,
    document_value: Any
) -> Dict[str, Any]:

    if field in EXACT_IDENTIFIER_FIELDS:

        return compare_exact_identifier(
            user_value,
            document_value,
            field
        )

    if field in DATE_FIELDS:

        return compare_dates(
            user_value,
            document_value
        )

    if field in NUMERIC_FIELDS:

        return compare_numbers(
            user_value,
            document_value,
            field
        )

    return compare_text(
        user_value,
        document_value
    )


def build_application_only_result(
    field: str,
    value: Any
) -> Dict[str, Any]:

    return {
        "field": field,
        "user_declared": value,
        "document_evidence": None,
        "status": "USER_DECLARED",
        "score": None,
        "indicator": "BLUE",
        "severity": None,
        "source_count": 0,
        "sources": [],
        "reason": (
            "This field represents the user's "
            "loan application request and is not "
            "directly verifiable from the supplied "
            "document profile."
        )
    }


def build_not_provided_result(
    field: str
) -> Dict[str, Any]:

    return {
        "field": field,
        "user_declared": None,
        "document_evidence": None,
        "status": "USER_FIELD_NOT_PROVIDED",
        "score": None,
        "indicator": "GRAY",
        "severity": None,
        "source_count": 0,
        "sources": [],
        "reason": (
            "The frontend application did not "
            "provide a value for this field."
        )
    }


def reconcile_application_field(
    field: str,
    user_value: Any,
    document_profile: Dict[str, Any]
) -> Dict[str, Any]:

    if field in APPLICATION_ONLY_FIELDS:

        return build_application_only_result(
            field,
            user_value
        )

    document_result = find_document_value(
        document_profile,
        field
    )

    if not document_result[
        "found"
    ]:

        return {
            "field": field,
            "user_declared": user_value,
            "document_evidence": None,
            "status": "NO_DOCUMENT_EVIDENCE",
            "score": None,
            "indicator": "GRAY",
            "severity": None,
            "source_count": 0,
            "sources": [],
            "reason": (
                "No corresponding field was found "
                "in the verified document profile."
            )
        }

    document_value = (
        document_result[
            "value"
        ]
    )

    comparison = compare_field(
        field,
        user_value,
        document_value
    )

    status = comparison[
        "status"
    ]

    score = comparison[
        "score"
    ]

    severity = determine_severity(
        field,
        status
    )

    if status in {
        "NORMALIZED_MATCH",
        "MASKED_MATCH"
    }:

        indicator = "GREEN"

    elif status == "FINANCIAL_DIFFERENCE":

        indicator = "YELLOW"

    elif status == "UNRESOLVED_CONFLICT":

        indicator = (
            "RED"
            if severity in {
                "CRITICAL",
                "HIGH"
            }
            else "YELLOW"
        )

    else:

        indicator = "GRAY"

    source_information = (
        get_source_information(
            document_profile,
            document_result[
                "path"
            ]
        )
    )

    return {
        "field": field,

        "user_declared": user_value,

        "document_evidence": {
            "value": document_value,
            "path": document_result[
                "path"
            ],
            "section": document_result[
                "section"
            ],
            "field": document_result[
                "field"
            ]
        },

        "status": status,

        "score": score,

        "indicator": indicator,

        "severity": severity,

        "source_count": (
            source_information.get(
                "source_count",
                0
            )
        ),

        "sources": (
            source_information.get(
                "sources",
                []
            )
        ),

        "document_consistency_status": (
            source_information.get(
                "document_consistency_status"
            )
        ),

        "document_consistency_score": (
            source_information.get(
                "document_consistency_score"
            )
        ),

        "document_confidence": (
            source_information.get(
                "document_confidence"
            )
        ),

        "reason": comparison[
            "reason"
        ]
    }


def calculate_application_score(
    field_results: List[Dict[str, Any]]
) -> Dict[str, Any]:

    comparable_scores = []

    matched_fields = 0

    conflict_fields = 0

    critical_conflicts = 0

    high_conflicts = 0

    medium_conflicts = 0

    document_verified_fields = 0

    single_source_fields = 0

    no_document_evidence = 0

    user_declared_only = 0

    for result in field_results:

        status = result.get(
            "status"
        )

        score = result.get(
            "score"
        )

        if status == "USER_DECLARED":

            user_declared_only += 1

            continue

        if status == (
            "USER_FIELD_NOT_PROVIDED"
        ):

            continue

        if status == (
            "NO_DOCUMENT_EVIDENCE"
        ):

            no_document_evidence += 1

            continue

        if (
            score is not None
            and status != (
                "FINANCIAL_DIFFERENCE"
            )
        ):

            comparable_scores.append(
                float(score)
            )

        if status in {
            "NORMALIZED_MATCH",
            "MASKED_MATCH"
        }:

            matched_fields += 1

        if status == "UNRESOLVED_CONFLICT":

            conflict_fields += 1

            severity = result.get(
                "severity"
            )

            if severity == "CRITICAL":

                critical_conflicts += 1

            elif severity == "HIGH":

                high_conflicts += 1

            else:

                medium_conflicts += 1

        source_count = result.get(
            "source_count",
            0
        )

        if source_count >= 2:

            document_verified_fields += 1

        elif source_count == 1:

            single_source_fields += 1

    if comparable_scores:

        score = (
            sum(
                comparable_scores
            )
            / len(
                comparable_scores
            )
        )

    else:

        score = None

    if critical_conflicts > 0:

        status = "CRITICAL"

        indicator = "RED"

    elif (
        high_conflicts > 0
        or medium_conflicts > 0
    ):

        status = "WARNING"

        indicator = "YELLOW"

    elif score is None:

        status = "NOT_ASSESSABLE"

        indicator = "GRAY"

    elif score >= 90:

        status = "PASS"

        indicator = "GREEN"

    elif score >= 70:

        status = "WARNING"

        indicator = "YELLOW"

    else:

        status = "CRITICAL"

        indicator = "RED"

    return {
        "score": (
            round(
                score,
                2
            )
            if score is not None
            else None
        ),

        "status": status,

        "indicator": indicator,

        "comparable_fields": len(
            comparable_scores
        ),

        "matched_fields": matched_fields,

        "conflict_fields": (
            conflict_fields
        ),

        "critical_conflicts": (
            critical_conflicts
        ),

        "high_conflicts": (
            high_conflicts
        ),

        "medium_conflicts": (
            medium_conflicts
        ),

        "document_verified_fields": (
            document_verified_fields
        ),

        "single_source_fields": (
            single_source_fields
        ),

        "no_document_evidence_fields": (
            no_document_evidence
        ),

        "user_declared_only_fields": (
            user_declared_only
        )
    }


def reconcile_application(
    application_data: Dict[str, Any],
    verified_document_profile: Dict[str, Any]
) -> Dict[str, Any]:

    application_data = safe_dict(
        application_data
    )

    verified_document_profile = safe_dict(
        verified_document_profile
    )

    field_results = []

    for field, user_value in (
        application_data.items()
    ):

        if field == "application_id":

            continue

        result = reconcile_application_field(
            field,
            user_value,
            verified_document_profile
        )

        field_results.append(
            result
        )

    grouped_results = {}

    for result in field_results:

        grouped_results[
            result["field"]
        ] = result

    summary = calculate_application_score(
        field_results
    )

    critical_discrepancies = [
        result
        for result in field_results
        if result.get(
            "severity"
        ) == "CRITICAL"
    ]

    high_discrepancies = [
        result
        for result in field_results
        if result.get(
            "severity"
        ) == "HIGH"
    ]

    warnings = [
        result
        for result in field_results
        if (
            result.get(
                "indicator"
            ) == "YELLOW"
        )
    ]

    manual_review_required = (
        summary[
            "critical_conflicts"
        ] > 0
        or summary[
            "high_conflicts"
        ] > 0
    )

    if manual_review_required:

        final_status = "REVIEW_REQUIRED"

    elif summary[
        "status"
    ] == "PASS":

        final_status = "VERIFIED"

    elif summary[
        "status"
    ] == "WARNING":

        final_status = "REVIEW_REQUIRED"

    else:

        final_status = "NOT_ASSESSABLE"

    return {
        "status": final_status,

        "application_consistency": summary,

        "manual_review_required": (
            manual_review_required
        ),

        "fields": grouped_results,

        "discrepancies": {
            "critical": (
                critical_discrepancies
            ),

            "high": (
                high_discrepancies
            ),

            "warnings": warnings
        },

        "application_only_fields": [
            result
            for result in field_results
            if result.get(
                "status"
            ) == "USER_DECLARED"
        ],

        "unverified_fields": [
            result
            for result in field_results
            if result.get(
                "status"
            ) == "NO_DOCUMENT_EVIDENCE"
        ]
    }


def reconcile_application_with_document_profile(
    application_data: Dict[str, Any],
    digital_applicant_profile: Dict[str, Any]
) -> Dict[str, Any]:

    document_profile = {}

    profile = safe_dict(
        digital_applicant_profile
    )

    document_profile[
        "applicant"
    ] = safe_dict(
        profile.get(
            "applicant"
        )
    )

    document_profile[
        "identity"
    ] = safe_dict(
        profile.get(
            "applicant"
        )
    )

    document_profile[
        "employment"
    ] = safe_dict(
        profile.get(
            "employment"
        )
    )

    document_profile[
        "income"
    ] = safe_dict(
        profile.get(
            "income"
        )
    )

    document_profile[
        "banking"
    ] = safe_dict(
        profile.get(
            "banking"
        )
    )

    document_profile[
        "tax"
    ] = safe_dict(
        profile.get(
            "tax"
        )
    )

    return reconcile_application(
        application_data,
        document_profile
    )