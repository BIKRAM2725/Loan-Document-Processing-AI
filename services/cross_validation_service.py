import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional


def clean_alphanumeric(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(value).strip().lower()

    value = re.sub(
        r"[^a-z0-9]",
        "",
        value
    )

    return value or None


def normalize_name(
    value: Any
) -> Optional[str]:

    return clean_alphanumeric(value)


def normalize_company_name(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(value).strip().lower()

    value = re.sub(
        r"[^a-z0-9\s]",
        " ",
        value
    )

    words = value.split()

    suffixes = {
        "limited",
        "limitd",
        "ltd",
        "private",
        "pvt",
        "pvtltd",
        "llp",
        "inc",
        "incorporated",
        "corporation",
        "corp",
        "company",
        "co"
    }

    words = [
        word
        for word in words
        if word not in suffixes
    ]

    return "".join(words) or None


def normalize_pan(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    return re.sub(
        r"\s+",
        "",
        str(value)
    ).upper()


def normalize_aadhaar(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    return re.sub(
        r"\D",
        "",
        str(value)
    ) or None


def normalize_account(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    return re.sub(
        r"\s+",
        "",
        str(value)
    ).upper()


def similarity(
    value1: Any,
    value2: Any
) -> float:

    if not value1 or not value2:
        return 0.0

    return SequenceMatcher(
        None,
        str(value1),
        str(value2)
    ).ratio()


def names_match(
    name1: Any,
    name2: Any
) -> bool:

    first = normalize_name(name1)
    second = normalize_name(name2)

    if not first or not second:
        return False

    if first == second:
        return True

    return similarity(
        first,
        second
    ) >= 0.90


def companies_match(
    company1: Any,
    company2: Any
) -> bool:

    first = normalize_company_name(company1)
    second = normalize_company_name(company2)

    if not first or not second:
        return False

    if first == second:
        return True

    score = similarity(
        first,
        second
    )

    if score >= 0.82:
        return True

    if (
        first.startswith(second)
        or second.startswith(first)
    ):

        return abs(
            len(first) - len(second)
        ) <= 6

    return False


def is_masked_account(
    value: Any
) -> bool:

    if value is None:
        return False

    value = str(value).upper()

    return (
        "X" in value
        or "*" in value
    )


def accounts_match(
    account1: Any,
    account2: Any
) -> bool:

    first = normalize_account(account1)
    second = normalize_account(account2)

    if not first or not second:
        return False

    if first == second:
        return True

    if is_masked_account(first):
        visible = re.sub(
            r"[^0-9]",
            "",
            first
        )

        if visible and second.endswith(visible):
            return True

    if is_masked_account(second):
        visible = re.sub(
            r"[^0-9]",
            "",
            second
        )

        if visible and first.endswith(visible):
            return True

    return False


def add_discrepancy(
    discrepancies: List[Dict[str, Any]],
    discrepancy_type: str,
    severity: str,
    field: str,
    documents: List[str],
    values: List[Any],
    message: str
):

    discrepancies.append(
        {
            "type": discrepancy_type,
            "severity": severity,
            "field": field,
            "documents": documents,
            "values": values,
            "message": message
        }
    )


def validate_identity_consistency(
    documents: List[Dict[str, Any]],
    discrepancies: List[Dict[str, Any]]
):

    records = []

    for document in documents:

        structured = document.get(
            "structured_data",
            {}
        )

        identity = structured.get(
            "identity",
            {}
        )

        if not isinstance(
            identity,
            dict
        ):
            continue

        if not any(
            [
                identity.get("name"),
                identity.get("pan_number"),
                identity.get("aadhaar_number")
            ]
        ):
            continue

        records.append(
            {
                "file_name": document.get(
                    "file_name"
                ),
                "name": identity.get(
                    "name"
                ),
                "father_name": identity.get(
                    "father_name"
                ),
                "date_of_birth": identity.get(
                    "date_of_birth"
                ),
                "pan": identity.get(
                    "pan_number"
                ),
                "aadhaar": identity.get(
                    "aadhaar_number"
                )
            }
        )

    name_records = [
        record
        for record in records
        if record.get("name")
    ]

    for i in range(len(name_records)):

        for j in range(
            i + 1,
            len(name_records)
        ):

            first = name_records[i]
            second = name_records[j]

            if not names_match(
                first["name"],
                second["name"]
            ):

                add_discrepancy(
                    discrepancies,
                    "NAME_MISMATCH",
                    "HIGH",
                    "identity.name",
                    [
                        first["file_name"],
                        second["file_name"]
                    ],
                    [
                        first["name"],
                        second["name"]
                    ],
                    "Applicant names differ across documents"
                )

    pan_records = [
        record
        for record in records
        if record.get("pan")
    ]

    for i in range(len(pan_records)):

        for j in range(
            i + 1,
            len(pan_records)
        ):

            first_pan = normalize_pan(
                pan_records[i]["pan"]
            )

            second_pan = normalize_pan(
                pan_records[j]["pan"]
            )

            if (
                first_pan
                and second_pan
                and first_pan != second_pan
            ):

                add_discrepancy(
                    discrepancies,
                    "PAN_MISMATCH",
                    "CRITICAL",
                    "identity.pan_number",
                    [
                        pan_records[i]["file_name"],
                        pan_records[j]["file_name"]
                    ],
                    [
                        pan_records[i]["pan"],
                        pan_records[j]["pan"]
                    ],
                    "Different PAN values found"
                )

    aadhaar_records = [
        record
        for record in records
        if record.get("aadhaar")
    ]

    for i in range(len(aadhaar_records)):

        for j in range(
            i + 1,
            len(aadhaar_records)
        ):

            first = normalize_aadhaar(
                aadhaar_records[i]["aadhaar"]
            )

            second = normalize_aadhaar(
                aadhaar_records[j]["aadhaar"]
            )

            if (
                first
                and second
                and first != second
            ):

                add_discrepancy(
                    discrepancies,
                    "AADHAAR_MISMATCH",
                    "CRITICAL",
                    "identity.aadhaar_number",
                    [
                        aadhaar_records[i]["file_name"],
                        aadhaar_records[j]["file_name"]
                    ],
                    [
                        aadhaar_records[i]["aadhaar"],
                        aadhaar_records[j]["aadhaar"]
                    ],
                    "Different Aadhaar values found"
                )

    dob_records = [
        record
        for record in records
        if record.get("date_of_birth")
    ]

    for i in range(len(dob_records)):

        for j in range(
            i + 1,
            len(dob_records)
        ):

            first = normalize_name(
                dob_records[i]["date_of_birth"]
            )

            second = normalize_name(
                dob_records[j]["date_of_birth"]
            )

            if (
                first
                and second
                and first != second
            ):

                add_discrepancy(
                    discrepancies,
                    "DOB_MISMATCH",
                    "HIGH",
                    "identity.date_of_birth",
                    [
                        dob_records[i]["file_name"],
                        dob_records[j]["file_name"]
                    ],
                    [
                        dob_records[i]["date_of_birth"],
                        dob_records[j]["date_of_birth"]
                    ],
                    "Date of birth differs across documents"
                )


def validate_tax_identity_consistency(
    documents: List[Dict[str, Any]],
    discrepancies: List[Dict[str, Any]]
):

    records = []

    for document in documents:

        structured = document.get(
            "structured_data",
            {}
        )

        identity = structured.get(
            "identity",
            {}
        )

        tax = structured.get(
            "tax",
            {}
        )

        file_name = document.get(
            "file_name"
        )

        if isinstance(
            identity,
            dict
        ):

            pan = identity.get(
                "pan_number"
            )

            if pan:
                records.append(
                    {
                        "file_name": file_name,
                        "pan": pan
                    }
                )

        if isinstance(
            tax,
            dict
        ):

            pan = tax.get(
                "pan_number"
            )

            if pan:
                records.append(
                    {
                        "file_name": file_name,
                        "pan": pan
                    }
                )

    for i in range(len(records)):

        for j in range(
            i + 1,
            len(records)
        ):

            if (
                records[i]["file_name"]
                == records[j]["file_name"]
            ):
                continue

            first = normalize_pan(
                records[i]["pan"]
            )

            second = normalize_pan(
                records[j]["pan"]
            )

            if (
                first
                and second
                and first != second
            ):

                add_discrepancy(
                    discrepancies,
                    "PAN_MISMATCH",
                    "CRITICAL",
                    "pan_number",
                    [
                        records[i]["file_name"],
                        records[j]["file_name"]
                    ],
                    [
                        records[i]["pan"],
                        records[j]["pan"]
                    ],
                    "PAN differs across identity and tax evidence"
                )


def extract_employer_evidence(
    document: Dict[str, Any]
) -> List[str]:

    values = []

    structured = document.get(
        "structured_data",
        {}
    )

    employment = structured.get(
        "employment",
        {}
    )

    if isinstance(
        employment,
        dict
    ):

        employer = employment.get(
            "employer"
        )

        if employer:
            values.append(
                str(employer).strip()
            )

    result = []
    seen = set()

    for value in values:

        normalized = normalize_company_name(
            value
        )

        if (
            normalized
            and normalized not in seen
        ):

            seen.add(
                normalized
            )

            result.append(value)

    return result


def validate_employment_consistency(
    documents: List[Dict[str, Any]],
    discrepancies: List[Dict[str, Any]]
):

    records = []

    for document in documents:

        values = extract_employer_evidence(
            document
        )

        if values:

            records.append(
                {
                    "file_name": document.get(
                        "file_name"
                    ),
                    "values": values
                }
            )

    for i in range(len(records)):

        for j in range(
            i + 1,
            len(records)
        ):

            matched = False

            for first_value in records[i]["values"]:

                for second_value in records[j]["values"]:

                    if companies_match(
                        first_value,
                        second_value
                    ):

                        matched = True
                        break

                if matched:
                    break

            if not matched:

                add_discrepancy(
                    discrepancies,
                    "EMPLOYER_MISMATCH",
                    "MEDIUM",
                    "employment.employer",
                    [
                        records[i]["file_name"],
                        records[j]["file_name"]
                    ],
                    [
                        records[i]["values"],
                        records[j]["values"]
                    ],
                    "Employer identity differs across documents"
                )


def validate_bank_consistency(
    documents: List[Dict[str, Any]],
    discrepancies: List[Dict[str, Any]]
):

    records = []

    for document in documents:

        banking = (
            document
            .get("structured_data", {})
            .get("banking", {})
        )

        if not isinstance(
            banking,
            dict
        ):
            continue

        account = banking.get(
            "account_number"
        )

        if account:
            records.append(
                {
                    "file_name": document.get(
                        "file_name"
                    ),
                    "account_number": account
                }
            )

    for i in range(len(records)):

        for j in range(
            i + 1,
            len(records)
        ):

            if not accounts_match(
                records[i]["account_number"],
                records[j]["account_number"]
            ):

                add_discrepancy(
                    discrepancies,
                    "ACCOUNT_NUMBER_MISMATCH",
                    "HIGH",
                    "banking.account_number",
                    [
                        records[i]["file_name"],
                        records[j]["file_name"]
                    ],
                    [
                        records[i]["account_number"],
                        records[j]["account_number"]
                    ],
                    "Bank account numbers could not be reconciled"
                )


def collect_internal_contradictions(
    documents: List[Dict[str, Any]],
    discrepancies: List[Dict[str, Any]]
):

    for document in documents:

        structured = document.get(
            "structured_data",
            {}
        )

        contradictions = structured.get(
            "contradictions",
            []
        )

        if not isinstance(
            contradictions,
            list
        ):
            continue

        for contradiction in contradictions:

            if not isinstance(
                contradiction,
                dict
            ):
                continue

            discrepancies.append(
                {
                    "type": "INTERNAL_DOCUMENT_CONTRADICTION",
                    "severity": "HIGH",
                    "field": contradiction.get(
                        "field"
                    ),
                    "documents": [
                        document.get(
                            "file_name"
                        )
                    ],
                    "values": contradiction.get(
                        "values"
                    ),
                    "message": (
                        contradiction.get(
                            "reason"
                        )
                        or
                        "Conflicting values detected inside the document"
                    )
                }
            )


def cross_validate_documents(
    documents: List[Dict[str, Any]]
) -> Dict[str, Any]:

    if not documents:

        return {
            "status": "NOT_ASSESSABLE",
            "total_documents": 0,
            "total_discrepancies": 0,
            "critical_discrepancies": 0,
            "high_discrepancies": 0,
            "medium_discrepancies": 0,
            "discrepancies": []
        }

    discrepancies = []

    validate_identity_consistency(
        documents,
        discrepancies
    )

    validate_tax_identity_consistency(
        documents,
        discrepancies
    )

    validate_employment_consistency(
        documents,
        discrepancies
    )

    validate_bank_consistency(
        documents,
        discrepancies
    )

    collect_internal_contradictions(
        documents,
        discrepancies
    )

    critical_count = sum(
        1
        for item in discrepancies
        if item.get(
            "severity"
        ) == "CRITICAL"
    )

    high_count = sum(
        1
        for item in discrepancies
        if item.get(
            "severity"
        ) == "HIGH"
    )

    medium_count = sum(
        1
        for item in discrepancies
        if item.get(
            "severity"
        ) == "MEDIUM"
    )

    if not discrepancies:

        status = (
            "NOT_ASSESSABLE"
            if len(documents) == 1
            else "PASS"
        )

    else:

        status = "REVIEW"

    return {
        "status": status,
        "total_documents": len(documents),
        "total_discrepancies": len(
            discrepancies
        ),
        "critical_discrepancies": critical_count,
        "high_discrepancies": high_count,
        "medium_discrepancies": medium_count,
        "discrepancies": discrepancies
    }