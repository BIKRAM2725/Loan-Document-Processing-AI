import re
from datetime import datetime, date
from typing import Any


PAN_PATTERN = re.compile(
    r"^[A-Z]{5}[0-9]{4}[A-Z]$"
)


def validate_pan(
    pan: Any
) -> tuple[bool, str | None]:

    if not pan:
        return False, "PAN is missing"

    pan = str(
        pan
    ).strip().upper()

    if not PAN_PATTERN.fullmatch(
        pan
    ):
        return (
            False,
            f"Invalid PAN format: {pan}"
        )

    return True, None


def validate_aadhaar(
    aadhaar: Any
) -> tuple[bool, str | None]:

    if not aadhaar:
        return (
            False,
            "Aadhaar number is missing"
        )

    aadhaar = re.sub(
        r"\s+",
        "",
        str(aadhaar)
    )

    if not aadhaar.isdigit():
        return (
            False,
            "Aadhaar must contain only digits"
        )

    if len(aadhaar) != 12:
        return (
            False,
            "Aadhaar must contain exactly 12 digits"
        )

    return True, None


def parse_date(
    value: Any
) -> date | None:

    if value is None:
        return None

    value = str(
        value
    ).strip()

    formats = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%d/%m/%y",
        "%d-%b-%Y",
        "%d-%B-%Y",
        "%Y/%m/%d"
    ]

    for fmt in formats:

        try:
            return datetime.strptime(
                value,
                fmt
            ).date()

        except ValueError:
            continue

    return None


def validate_date(
    date_value: Any,
    field_name: str = "Date"
) -> tuple[bool, str | None]:

    if not date_value:
        return (
            False,
            f"{field_name} is missing"
        )

    parsed_date = parse_date(
        date_value
    )

    if parsed_date is None:
        return (
            False,
            f"Invalid {field_name} format: "
            f"{date_value}"
        )

    if parsed_date > date.today():
        return (
            False,
            f"{field_name} cannot be in the future"
        )

    return True, None


def parse_number(
    value: Any
) -> float | None:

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

    cleaned = str(
        value
    )

    cleaned = (
        cleaned
        .replace(",", "")
        .replace("₹", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .replace("$", "")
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


def validate_positive_number(
    value: Any,
    field_name: str
) -> tuple[bool, str | None]:

    if value is None or value == "":
        return (
            False,
            f"{field_name} is missing"
        )

    number = parse_number(
        value
    )

    if number is None:
        return (
            False,
            f"{field_name} must be numeric"
        )

    if number <= 0:
        return (
            False,
            f"{field_name} must be greater than 0"
        )

    return True, None


def validate_non_negative_number(
    value: Any,
    field_name: str
) -> tuple[bool, str | None]:

    if value is None or value == "":
        return (
            False,
            f"{field_name} is missing"
        )

    number = parse_number(
        value
    )

    if number is None:
        return (
            False,
            f"{field_name} must be numeric"
        )

    if number < 0:
        return (
            False,
            f"{field_name} cannot be negative"
        )

    return True, None


def validate_bank_account(
    account_number: Any
) -> tuple[bool, str | None]:

    if not account_number:
        return (
            False,
            "Bank account number is missing"
        )

    value = re.sub(
        r"\s+",
        "",
        str(account_number)
    )

    upper_value = value.upper()

    if (
        "*" in value
        or "X" in upper_value
    ):

        visible_digits = re.sub(
            r"[^0-9]",
            "",
            value
        )

        if len(
            visible_digits
        ) >= 4:

            return True, None

        return (
            False,
            "Masked bank account number "
            "does not contain enough digits"
        )

    if not value.isdigit():

        return (
            False,
            "Bank account number must contain only digits"
        )

    if not 9 <= len(value) <= 18:

        return (
            False,
            "Bank account number must contain 9-18 digits"
        )

    return True, None


def validate_text(
    value: Any,
    field_name: str
) -> tuple[bool, str | None]:

    if value is None:
        return (
            False,
            f"{field_name} is missing"
        )

    if not str(
        value
    ).strip():

        return (
            False,
            f"{field_name} is missing"
        )

    return True, None


def validate_document(
    structured_data: dict
) -> dict:

    errors = []
    checks = []

    if not isinstance(
        structured_data,
        dict
    ):

        return {
            "validation_status": "FAIL",
            "document_category": "OTHER",
            "document_subtype": "UNKNOWN",
            "total_checks": 0,
            "passed_checks": 0,
            "failed_checks": 1,
            "checks": [],
            "errors": [
                "Structured data must be a JSON object"
            ]
        }

    understanding = structured_data.get(
        "document_understanding",
        {}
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

    subtype = (
        understanding.get(
            "subtype"
        )
        or "UNKNOWN"
    )

    confidence = understanding.get(
        "confidence"
    )

    sections = {}

    section_names = [
        "identity",
        "employment",
        "income",
        "banking",
        "tax",
        "business",
        "agriculture",
        "property",
        "document_specific"
    ]

    for section_name in section_names:

        section = structured_data.get(
            section_name,
            {}
        )

        if not isinstance(
            section,
            dict
        ):
            section = {}

        sections[
            section_name
        ] = section

    identity = sections[
        "identity"
    ]

    employment = sections[
        "employment"
    ]

    income = sections[
        "income"
    ]

    banking = sections[
        "banking"
    ]

    tax = sections[
        "tax"
    ]

    business = sections[
        "business"
    ]

    agriculture = sections[
        "agriculture"
    ]

    property_data = sections[
        "property"
    ]

    document_specific = sections[
        "document_specific"
    ]

    contradictions = structured_data.get(
        "contradictions",
        []
    )

    if not isinstance(
        contradictions,
        list
    ):
        contradictions = []

    def add_check(
        field: str,
        valid: bool,
        error: str | None = None,
        required: bool = True
    ):

        checks.append(
            {
                "field": field,
                "valid": valid,
                "required": required,
                "error": error
            }
        )

        if (
            not valid
            and error
        ):
            errors.append(
                error
            )

    if confidence is not None:

        try:

            confidence_value = float(
                confidence
            )

            valid = (
                0 <= confidence_value <= 1
            )

            add_check(
                "document_understanding.confidence",
                valid,
                None
                if valid
                else "Document confidence must be between 0 and 1"
            )

        except (
            ValueError,
            TypeError
        ):

            add_check(
                "document_understanding.confidence",
                False,
                "Document confidence must be numeric"
            )

    add_check(
        "document_understanding.category",
        bool(
            str(
                category
            ).strip()
        ),
        None
        if str(
            category
        ).strip()
        else "Document category is missing"
    )

    add_check(
        "document_understanding.subtype",
        bool(
            str(
                subtype
            ).strip()
        ),
        None
        if str(
            subtype
        ).strip()
        else "Document subtype is missing"
    )

    if identity.get(
        "name"
    ) is not None:

        valid, error = validate_text(
            identity.get(
                "name"
            ),
            "identity.name"
        )

        add_check(
            "identity.name",
            valid,
            error,
            False
        )

    if identity.get(
        "aadhaar_number"
    ) is not None:

        valid, error = validate_aadhaar(
            identity.get(
                "aadhaar_number"
            )
        )

        add_check(
            "identity.aadhaar_number",
            valid,
            error,
            False
        )

    if identity.get(
        "pan_number"
    ) is not None:

        valid, error = validate_pan(
            identity.get(
                "pan_number"
            )
        )

        add_check(
            "identity.pan_number",
            valid,
            error,
            False
        )

    if identity.get(
        "date_of_birth"
    ) is not None:

        valid, error = validate_date(
            identity.get(
                "date_of_birth"
            ),
            "identity.date_of_birth"
        )

        add_check(
            "identity.date_of_birth",
            valid,
            error,
            False
        )

    for field in [
        "employer",
        "employee_id",
        "designation",
        "employment_type"
    ]:

        value = employment.get(
            field
        )

        if value is not None:

            valid, error = validate_text(
                value,
                f"employment.{field}"
            )

            add_check(
                f"employment.{field}",
                valid,
                error,
                False
            )

    if employment.get(
        "joining_date"
    ) is not None:

        valid, error = validate_date(
            employment.get(
                "joining_date"
            ),
            "employment.joining_date"
        )

        add_check(
            "employment.joining_date",
            valid,
            error,
            False
        )

    for field in [
        "monthly_income",
        "annual_income",
        "gross_income",
        "net_income"
    ]:

        value = income.get(
            field
        )

        if value is not None:

            valid, error = validate_positive_number(
                value,
                f"income.{field}"
            )

            add_check(
                f"income.{field}",
                valid,
                error,
                False
            )

    if income.get(
        "tax_deducted"
    ) is not None:

        valid, error = validate_non_negative_number(
            income.get(
                "tax_deducted"
            ),
            "income.tax_deducted"
        )

        add_check(
            "income.tax_deducted",
            valid,
            error,
            False
        )

    if banking.get(
        "account_number"
    ) is not None:

        valid, error = validate_bank_account(
            banking.get(
                "account_number"
            )
        )

        add_check(
            "banking.account_number",
            valid,
            error,
            False
        )

    for field in [
        "opening_balance",
        "closing_balance",
        "total_credits",
        "total_debits",
        "average_balance"
    ]:

        value = banking.get(
            field
        )

        if value is not None:

            valid, error = validate_non_negative_number(
                value,
                f"banking.{field}"
            )

            add_check(
                f"banking.{field}",
                valid,
                error,
                False
            )

    for field in [
        "statement_start_date",
        "statement_end_date"
    ]:

        value = banking.get(
            field
        )

        if value is not None:

            valid, error = validate_date(
                value,
                f"banking.{field}"
            )

            add_check(
                f"banking.{field}",
                valid,
                error,
                False
            )

    if tax.get(
        "pan_number"
    ) is not None:

        valid, error = validate_pan(
            tax.get(
                "pan_number"
            )
        )

        add_check(
            "tax.pan_number",
            valid,
            error,
            False
        )

    for field in [
        "gross_total_income",
        "gross_salary",
        "taxable_income"
    ]:

        value = tax.get(
            field
        )

        if value is not None:

            valid, error = validate_positive_number(
                value,
                f"tax.{field}"
            )

            add_check(
                f"tax.{field}",
                valid,
                error,
                False
            )

    if tax.get(
        "tax_deducted"
    ) is not None:

        valid, error = validate_non_negative_number(
            tax.get(
                "tax_deducted"
            ),
            "tax.tax_deducted"
        )

        add_check(
            "tax.tax_deducted",
            valid,
            error,
            False
        )

    if business.get(
        "annual_turnover"
    ) is not None:

        valid, error = validate_positive_number(
            business.get(
                "annual_turnover"
            ),
            "business.annual_turnover"
        )

        add_check(
            "business.annual_turnover",
            valid,
            error,
            False
        )

    if agriculture.get(
        "agricultural_income"
    ) is not None:

        valid, error = validate_positive_number(
            agriculture.get(
                "agricultural_income"
            ),
            "agriculture.agricultural_income"
        )

        add_check(
            "agriculture.agricultural_income",
            valid,
            error,
            False
        )

    if agriculture.get(
        "land_area"
    ) is not None:

        valid, error = validate_positive_number(
            agriculture.get(
                "land_area"
            ),
            "agriculture.land_area"
        )

        add_check(
            "agriculture.land_area",
            valid,
            error,
            False
        )

    if property_data.get(
        "land_area"
    ) is not None:

        valid, error = validate_positive_number(
            property_data.get(
                "land_area"
            ),
            "property.land_area"
        )

        add_check(
            "property.land_area",
            valid,
            error,
            False
        )

    for key, value in document_specific.items():

        if isinstance(
            value,
            (int, float)
        ):

            valid, error = validate_non_negative_number(
                value,
                f"document_specific.{key}"
            )

            add_check(
                f"document_specific.{key}",
                valid,
                error,
                False
            )

    if contradictions:

        add_check(
            "contradictions",
            False,
            (
                f"{len(contradictions)} internal "
                "document contradiction(s) detected"
            ),
            False
        )

    else:

        add_check(
            "contradictions",
            True,
            None,
            False
        )

    all_sections = list(
        sections.values()
    )

    has_evidence = False

    for section in all_sections:

        for value in section.values():

            if (
                value is not None
                and value != ""
                and value != []
                and value != {}
            ):

                has_evidence = True
                break

        if has_evidence:
            break

    if not has_evidence:

        add_check(
            "document_data",
            False,
            "No structured evidence could be extracted"
        )

    total_checks = len(
        checks
    )

    passed_checks = sum(
        1
        for check in checks
        if check["valid"]
    )

    failed_checks = (
        total_checks
        - passed_checks
    )

    return {
        "validation_status": (
            "PASS"
            if not errors
            else "FAIL"
        ),
        "document_category": category,
        "document_subtype": subtype,
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "checks": checks,
        "errors": errors
    }