import json
import re
from typing import Any, Dict

from services.llm_service import ask_llm
from services.document_context_service import (
    build_compact_document_context
)
from services.bank_statement_service import (
    extract_transactions
)


BASE_PROMPT = """
You are an expert banking document intelligence engine.

Your job is to analyze one loan-related document and extract only
information supported by the supplied document evidence.

The document type is NOT known in advance.

You must determine:
1. document category
2. document subtype
3. relevant fields for that document
4. contradictions inside the document

Possible categories include:
IDENTITY
INCOME
EMPLOYMENT
BANKING
TAX
BUSINESS
AGRICULTURE
PROPERTY
INSURANCE
LEGAL
ASSET
LIABILITY
OTHER

The document may be an existing known type or a new/unseen type.

Strict rules:

1. Return ONLY valid JSON.
2. Never return markdown.
3. Never use code fences.
4. Never explain anything.
5. Never invent values.
6. Never guess missing values.
7. Use only supplied evidence.
8. Ignore obvious OCR garbage.
9. Ignore isolated low-confidence OCR noise.
10. Use layout, block type, confidence and selective bounding boxes when useful.
11. Use table structure for financial values.
12. Preserve identifiers exactly as supported by the evidence.
13. Preserve masked identifiers.
14. Never treat filename as reliable document evidence.
15. Never derive annual income from monthly income.
16. Never derive monthly income from annual income.
17. Never derive net income from taxable income.
18. Never derive taxable income from gross income.
19. Preserve financial periods exactly.
20. Report contradictions instead of silently choosing between conflicting values.

Important:

DO NOT return a universal schema.

DO NOT return unrelated null fields.

Return only fields that are relevant to the detected document.

For a known document type, use only the fields useful for that type.

For an unknown/new document type, return the useful fields inside data.

The output must remain compact.

Period rules:

- Payslip: preserve payroll period.
- Form 16 and tax documents: preserve financial year and assessment year.
- Bank statements: preserve statement period.
- Tax deducted from a payslip is not automatically annual tax.
- Monthly income is not automatically annual income.

Bank statement rule:

- Extract account-level information only.
- Do NOT return transaction arrays.
- Transaction rows will be extracted separately from the document table by Python.
- Do not omit account metadata because transactions are handled separately.

Return this structure:

{
  "document_understanding": {
    "category": "...",
    "subtype": "...",
    "confidence": 0.0,
    "reason": "..."
  },
  "data": {},
  "contradictions": []
}

The data object MUST contain only supported relevant fields.
"""


DOCUMENT_FIELD_GUIDANCE = {
    "AADHAAR": [
        "name",
        "father_name",
        "mother_name",
        "date_of_birth",
        "gender",
        "address",
        "aadhaar_number"
    ],

    "PAN": [
        "name",
        "father_name",
        "date_of_birth",
        "pan_number"
    ],

    "PAYSLIP": [
        "employee_name",
        "employer",
        "employee_id",
        "designation",
        "employment_type",
        "joining_date",
        "gross_salary",
        "net_salary",
        "total_deductions",
        "tax_deducted",
        "pay_period",
        "account_number",
        "payment_mode"
    ],

    "FORM_16": [
        "employee_name",
        "employer",
        "designation",
        "pan_number",
        "financial_year",
        "assessment_year",
        "gross_salary",
        "standard_deduction",
        "taxable_income",
        "tax_deducted",
        "tax_deposited",
        "issue_date",
        "employer_tan"
    ],

    "BANK_STATEMENT": [
        "account_holder",
        "bank_name",
        "account_number",
        "account_type",
        "currency",
        "statement_start_date",
        "statement_end_date",
        "opening_balance",
        "closing_balance",
        "total_credits",
        "total_debits",
        "average_balance"
    ],

    "ACCOUNT_STATEMENT": [
        "account_holder",
        "bank_name",
        "account_number",
        "account_type",
        "currency",
        "statement_start_date",
        "statement_end_date",
        "opening_balance",
        "closing_balance",
        "total_credits",
        "total_debits",
        "average_balance"
    ],

    "SALARY_SLIP": [
        "employee_name",
        "employer",
        "employee_id",
        "designation",
        "employment_type",
        "joining_date",
        "gross_salary",
        "net_salary",
        "total_deductions",
        "tax_deducted",
        "pay_period",
        "account_number",
        "payment_mode"
    ],

    "IDENTITY_CARD": [
        "name",
        "father_name",
        "mother_name",
        "date_of_birth",
        "gender",
        "address",
        "document_number",
        "issue_date",
        "issuer"
    ]
}


def clean_json_response(
    response: str
) -> str:

    if not response:
        return ""

    response = response.strip()

    response = response.replace(
        "```json",
        ""
    )

    response = response.replace(
        "```",
        ""
    )

    start = response.find(
        "{"
    )

    end = response.rfind(
        "}"
    )

    if start == -1 or end == -1:
        return ""

    return response[
        start:end + 1
    ]


def safe_number(
    value: Any
) -> Any:

    if value is None:
        return None

    if isinstance(
        value,
        (int, float)
    ):
        return value

    cleaned = (
        str(value)
        .replace(",", "")
        .replace("₹", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .strip()
    )

    try:

        number = float(
            cleaned
        )

        if number.is_integer():
            return int(number)

        return number

    except (
        ValueError,
        TypeError
    ):

        return value


def first_value(
    data: Dict[str, Any],
    *keys: str
) -> Any:

    for key in keys:

        value = data.get(
            key
        )

        if (
            value is not None
            and value != ""
        ):

            return value

    return None


def normalize_string(
    value: Any
) -> Any:

    if value is None:
        return None

    if not isinstance(
        value,
        str
    ):
        return value

    value = re.sub(
        r"\s+",
        " ",
        value
    ).strip()

    return value or None


def normalize_extracted_data(
    document_type: str,
    data: Dict[str, Any]
) -> Dict[str, Any]:

    normalized = {
        "identity": {},
        "employment": {},
        "income": {},
        "banking": {},
        "tax": {},
        "business": {},
        "agriculture": {},
        "property": {},
        "other": {},
        "document_specific": {}
    }

    if not isinstance(
        data,
        dict
    ):
        return normalized

    document_type = (
        str(
            document_type or ""
        )
        .strip()
        .upper()
    )

    if document_type in {
        "AADHAAR",
        "AADHAAR CARD"
    }:

        normalized["identity"] = {
            "name": normalize_string(
                first_value(
                    data,
                    "name"
                )
            ),
            "father_name": normalize_string(
                first_value(
                    data,
                    "father_name"
                )
            ),
            "mother_name": normalize_string(
                first_value(
                    data,
                    "mother_name"
                )
            ),
            "date_of_birth": normalize_string(
                first_value(
                    data,
                    "date_of_birth",
                    "dob"
                )
            ),
            "gender": normalize_string(
                first_value(
                    data,
                    "gender"
                )
            ),
            "address": normalize_string(
                first_value(
                    data,
                    "address"
                ),
            ),
            "pan_number": normalize_string(
                first_value(
                    data,
                    "pan_number"
                )
            ),
            "aadhaar_number": normalize_string(
                first_value(
                    data,
                    "aadhaar_number"
                )
            )
        }

    elif document_type == "PAN":

        normalized["identity"] = {
            "name": normalize_string(
                first_value(
                    data,
                    "name"
                )
            ),
            "father_name": normalize_string(
                first_value(
                    data,
                    "father_name"
                )
            ),
            "date_of_birth": normalize_string(
                first_value(
                    data,
                    "date_of_birth",
                    "dob"
                )
            ),
            "pan_number": normalize_string(
                first_value(
                    data,
                    "pan_number"
                )
            )
        }

    elif document_type in {
        "PAYSLIP",
        "SALARY SLIP",
        "SALARY_SLIP"
    }:

        employee_name = normalize_string(
            first_value(
                data,
                "employee_name",
                "name"
            )
        )

        employer = normalize_string(
            first_value(
                data,
                "employer",
                "company",
                "company_name"
            )
        )

        normalized["identity"] = {
            "name": employee_name
        }

        normalized["employment"] = {
            "employer": employer,
            "employee_id": normalize_string(
                first_value(
                    data,
                    "employee_id"
                )
            ),
            "designation": normalize_string(
                first_value(
                    data,
                    "designation"
                )
            ),
            "employment_type": normalize_string(
                first_value(
                    data,
                    "employment_type"
                )
            ),
            "joining_date": normalize_string(
                first_value(
                    data,
                    "joining_date"
                )
            )
        }

        normalized["income"] = {
            "income_source": "SALARY",
            "monthly_income": None,
            "annual_income": None,
            "gross_income": safe_number(
                first_value(
                    data,
                    "gross_salary",
                    "gross_income"
                )
            ),
            "net_income": safe_number(
                first_value(
                    data,
                    "net_salary",
                    "net_income"
                )
            ),
            "tax_deducted": safe_number(
                first_value(
                    data,
                    "tax_deducted",
                    "tds"
                )
            ),
            "income_period": normalize_string(
                first_value(
                    data,
                    "pay_period",
                    "period"
                )
            )
        }

        normalized["banking"] = {
            "account_number": normalize_string(
                first_value(
                    data,
                    "account_number"
                )
            )
        }

        normalized["document_specific"] = {
            key: value
            for key, value in data.items()
            if key not in {
                "employee_name",
                "name",
                "employer",
                "company",
                "company_name",
                "employee_id",
                "designation",
                "employment_type",
                "joining_date",
                "gross_salary",
                "gross_income",
                "net_salary",
                "net_income",
                "tax_deducted",
                "tds",
                "pay_period",
                "period",
                "account_number"
            }
        }

    elif document_type in {
        "FORM 16",
        "FORM_16",
        "FORM16"
    }:

        employee_name = normalize_string(
            first_value(
                data,
                "employee_name",
                "name"
            )
        )

        employer = normalize_string(
            first_value(
                data,
                "employer",
                "employer_name",
                "company"
            )
        )

        pan_number = normalize_string(
            first_value(
                data,
                "pan_number",
                "pan"
            )
        )

        normalized["identity"] = {
            "name": employee_name,
            "pan_number": pan_number
        }

        normalized["employment"] = {
            "employer": employer,
            "designation": normalize_string(
                first_value(
                    data,
                    "designation"
                )
            )
        }

        normalized["income"] = {
            "income_source": "SALARY",
            "monthly_income": None,
            "annual_income": safe_number(
                first_value(
                    data,
                    "gross_salary"
                )
            ),
            "gross_income": safe_number(
                first_value(
                    data,
                    "gross_salary"
                )
            ),
            "net_income": None,
            "tax_deducted": safe_number(
                first_value(
                    data,
                    "tax_deducted"
                )
            ),
            "income_period": normalize_string(
                first_value(
                    data,
                    "financial_year"
                )
            )
        }

        normalized["tax"] = {
            "pan_number": pan_number,
            "assessment_year": normalize_string(
                first_value(
                    data,
                    "assessment_year"
                )
            ),
            "financial_year": normalize_string(
                first_value(
                    data,
                    "financial_year"
                )
            ),
            "gross_total_income": safe_number(
                first_value(
                    data,
                    "gross_salary"
                )
            ),
            "gross_salary": safe_number(
                first_value(
                    data,
                    "gross_salary"
                )
            ),
            "taxable_income": safe_number(
                first_value(
                    data,
                    "taxable_income"
                )
            ),
            "tax_deducted": safe_number(
                first_value(
                    data,
                    "tax_deducted"
                )
            )
        }

        normalized["document_specific"] = {
            key: value
            for key, value in data.items()
            if key not in {
                "employee_name",
                "name",
                "employer",
                "employer_name",
                "company",
                "designation",
                "pan_number",
                "pan",
                "financial_year",
                "assessment_year",
                "gross_salary",
                "taxable_income",
                "tax_deducted"
            }
        }

    elif document_type in {
        "BANK STATEMENT",
        "ACCOUNT STATEMENT",
        "BANK_STATEMENT",
        "ACCOUNT_STATEMENT"
    }:

        account_holder = normalize_string(
            first_value(
                data,
                "account_holder",
                "name"
            )
        )

        account_number = normalize_string(
            first_value(
                data,
                "account_number"
            )
        )

        normalized["identity"] = {
            "name": account_holder
        }

        normalized["banking"] = {
            "bank_name": normalize_string(
                first_value(
                    data,
                    "bank_name"
                )
            ),
            "account_holder": account_holder,
            "account_number": account_number,
            "account_type": normalize_string(
                first_value(
                    data,
                    "account_type"
                )
            ),
            "currency": normalize_string(
                first_value(
                    data,
                    "currency"
                )
            ),
            "statement_start_date": normalize_string(
                first_value(
                    data,
                    "statement_start_date",
                    "start_date"
                )
            ),
            "statement_end_date": normalize_string(
                first_value(
                    data,
                    "statement_end_date",
                    "end_date"
                )
            ),
            "opening_balance": safe_number(
                first_value(
                    data,
                    "opening_balance"
                )
            ),
            "closing_balance": safe_number(
                first_value(
                    data,
                    "closing_balance"
                )
            ),
            "total_credits": safe_number(
                first_value(
                    data,
                    "total_credits"
                )
            ),
            "total_debits": safe_number(
                first_value(
                    data,
                    "total_debits"
                )
            ),
            "average_balance": safe_number(
                first_value(
                    data,
                    "average_balance"
                )
            )
        }

        normalized["document_specific"] = {
            key: value
            for key, value in data.items()
            if key not in {
                "account_holder",
                "name",
                "bank_name",
                "account_number",
                "account_type",
                "currency",
                "statement_start_date",
                "statement_end_date",
                "start_date",
                "end_date",
                "opening_balance",
                "closing_balance",
                "total_credits",
                "total_debits",
                "average_balance",
                "transactions"
            }
        }

    elif document_type in {
        "IDENTITY CARD",
        "IDENTITY_CARD",
        "DIGITAL_IDENTITY_CARD"
    }:

        normalized["identity"] = {
            "name": normalize_string(
                first_value(
                    data,
                    "name"
                )
            ),
            "father_name": normalize_string(
                first_value(
                    data,
                    "father_name"
                )
            ),
            "mother_name": normalize_string(
                first_value(
                    data,
                    "mother_name"
                )
            ),
            "date_of_birth": normalize_string(
                first_value(
                    data,
                    "date_of_birth",
                    "dob"
                )
            ),
            "gender": normalize_string(
                first_value(
                    data,
                    "gender"
                )
            ),
            "address": normalize_string(
                first_value(
                    data,
                    "address"
                )
            )
        }

        normalized["document_specific"] = {
            key: value
            for key, value in data.items()
            if key not in {
                "name",
                "father_name",
                "mother_name",
                "date_of_birth",
                "dob",
                "gender",
                "address"
            }
        }

    else:

        normalized["document_specific"] = {
            key: value
            for key, value in data.items()
        }

    return normalized


def build_empty_result() -> Dict[str, Any]:

    return {
        "document_understanding": {
            "category": "OTHER",
            "subtype": "UNKNOWN",
            "confidence": 0.0,
            "reason": None
        },
        "identity": {},
        "employment": {},
        "income": {},
        "banking": {},
        "tax": {},
        "business": {},
        "agriculture": {},
        "property": {},
        "other": {},
        "document_specific": {},
        "contradictions": []
    }


def normalize_document_type(
    subtype: Any
) -> str:

    if subtype is None:
        return "UNKNOWN"

    value = str(
        subtype
    ).strip().upper()

    aliases = {
        "AADHAAR CARD": "AADHAAR",
        "AADHAR": "AADHAAR",
        "FORM16": "FORM_16",
        "FORM 16": "FORM_16",
        "SALARY SLIP": "PAYSLIP",
        "PAY SLIP": "PAYSLIP",
        "BANK STATEMENT": "BANK_STATEMENT",
        "ACCOUNT STATEMENT": "ACCOUNT_STATEMENT",
        "IDENTITY CARD": "IDENTITY_CARD",
        "DIGITAL FINANCE IDENTITY CARD": "IDENTITY_CARD"
    }

    return aliases.get(
        value,
        value
    )


def extract_fields(
    document_data: Dict[str, Any]
) -> Dict[str, Any]:

    if not document_data:
        return build_empty_result()

    compact_context = (
        build_compact_document_context(
            document_data
        )
    )

    prompt = f"""
{BASE_PROMPT}

The following document-specific field guidance is provided only
to reduce output size after you determine the document type.

Possible fields by common document type:

{json.dumps(
    DOCUMENT_FIELD_GUIDANCE,
    ensure_ascii=False,
    separators=(",", ":")
)}

Important:

- First identify the document type.
- Then return only relevant fields.
- Do not include unused fields.
- Do not create null-filled common sections.
- For unknown documents, return only evidence-supported fields.
- For bank statements, do not return transactions.

DOCUMENT EVIDENCE:

{json.dumps(
    compact_context,
    ensure_ascii=False,
    separators=(",", ":")
)}
"""

    response = None

    try:

        response = ask_llm(
            prompt
        )

        print(
            "\nLLM RAW RESPONSE:"
        )

        print(
            response
        )

        cleaned = clean_json_response(
            response
        )

        if not cleaned:

            raise ValueError(
                "No JSON object found in LLM response"
            )

        parsed = json.loads(
            cleaned
        )

        if not isinstance(
            parsed,
            dict
        ):

            raise ValueError(
                "LLM response is not a JSON object"
            )

        understanding = (
            parsed.get(
                "document_understanding"
            )
            or {}
        )

        if not isinstance(
            understanding,
            dict
        ):

            understanding = {}

        category = (
            understanding.get(
                "category"
            )
            or "OTHER"
        )

        subtype = normalize_document_type(
            understanding.get(
                "subtype"
            )
        )

        confidence = understanding.get(
            "confidence",
            0.0
        )

        try:

            confidence = float(
                confidence
            )

        except (
            ValueError,
            TypeError
        ):

            confidence = 0.0

        confidence = max(
            0.0,
            min(
                1.0,
                confidence
            )
        )

        reason = normalize_string(
            understanding.get(
                "reason"
            )
        )

        data = parsed.get(
            "data",
            {}
        )

        if not isinstance(
            data,
            dict
        ):

            data = {}

        contradictions = parsed.get(
            "contradictions",
            []
        )

        if not isinstance(
            contradictions,
            list
        ):

            contradictions = []

        normalized = normalize_extracted_data(
            subtype,
            data
        )

        if subtype in {
            "BANK_STATEMENT",
            "ACCOUNT_STATEMENT"
        }:

            normalized[
                "document_specific"
            ].pop(
                "transactions",
                None
            )

            tables = (
                compact_context.get(
                    "tables",
                    []
                )
                or []
            )

            try:

                transactions = extract_transactions(
                    tables
                )

            except Exception as transaction_error:

                print(
                    "BANK TRANSACTION EXTRACTION ERROR:",
                    str(transaction_error)
                )

                transactions = []

                normalized[
                    "document_specific"
                ][
                    "transaction_extraction_error"
                ] = str(
                    transaction_error
                )

            if transactions:

                normalized[
                    "document_specific"
                ][
                    "transactions"
                ] = transactions

        result = {
            "document_understanding": {
                "category": str(
                    category
                ).strip().upper(),
                "subtype": subtype,
                "confidence": confidence,
                "reason": reason
            },
            **normalized,
            "contradictions": contradictions
        }

        return result

    except Exception as error:

        print(
            "JSON PARSE / EXTRACTION ERROR:",
            str(error)
        )

        result = build_empty_result()

        result[
            "extraction_error"
        ] = True

        result[
            "error_message"
        ] = str(
            error
        )

        result[
            "raw_response"
        ] = response

        return result