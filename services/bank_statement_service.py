import re
from typing import Any, Dict, List, Optional


HEADER_ALIASES = {
    "date": {
        "date",
        "txn date",
        "transaction date",
        "value date"
    },
    "description": {
        "description",
        "narration",
        "particulars",
        "transaction details",
        "remarks"
    },
    "reference_number": {
        "reference",
        "reference number",
        "ref",
        "ref no",
        "transaction id",
        "txn id"
    },
    "debit": {
        "debit",
        "withdrawal",
        "withdrawals",
        "dr",
        "debit amount"
    },
    "credit": {
        "credit",
        "deposit",
        "deposits",
        "cr",
        "credit amount"
    },
    "balance": {
        "balance",
        "closing balance",
        "available balance"
    }
}


def clean_cell(
    value: Any
) -> str:

    if value is None:
        return ""

    value = str(
        value
    )

    value = value.replace(
        "\n",
        " "
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip()


def normalize_header(
    value: str
) -> str:

    value = clean_cell(
        value
    ).lower()

    value = re.sub(
        r"[^a-z0-9 ]",
        "",
        value
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip()


def identify_column(
    value: str
) -> Optional[str]:

    normalized = normalize_header(
        value
    )

    for field, aliases in HEADER_ALIASES.items():

        if normalized in aliases:
            return field

    for field, aliases in HEADER_ALIASES.items():

        for alias in aliases:

            if alias in normalized:
                return field

    return None


def parse_amount(
    value: Any
) -> Optional[float]:

    if value is None:
        return None

    text = clean_cell(
        value
    )

    if not text:
        return None

    negative = (
        "(" in text
        and ")" in text
    )

    text = text.replace(
        ",",
        ""
    )

    text = text.replace(
        "₹",
        ""
    )

    text = re.sub(
        r"[^0-9.\-]",
        "",
        text
    )

    if not text:
        return None

    try:

        amount = float(
            text
        )

        if negative:
            amount = -abs(
                amount
            )

        return amount

    except ValueError:
        return None


def find_header_row(
    rows: List[List[str]]
) -> Optional[tuple[int, Dict[int, str]]]:

    for index, row in enumerate(
        rows
    ):

        mapping = {}

        for column_index, cell in enumerate(
            row
        ):

            field = identify_column(
                cell
            )

            if field:
                mapping[column_index] = field

        if (
            "date" in mapping.values()
            and (
                "description" in mapping.values()
                or "debit" in mapping.values()
                or "credit" in mapping.values()
            )
        ):

            return index, mapping

    return None


def row_is_summary(
    row: List[str]
) -> bool:

    combined = " ".join(
        clean_cell(
            cell
        ).lower()
        for cell in row
    )

    summary_words = {
        "total",
        "subtotal",
        "opening balance",
        "closing balance",
        "brought forward",
        "carried forward"
    }

    return any(
        word in combined
        for word in summary_words
    )


def build_transaction(
    row: List[str],
    mapping: Dict[int, str]
) -> Optional[Dict[str, Any]]:

    transaction = {}

    for index, field in mapping.items():

        if index >= len(row):
            continue

        value = clean_cell(
            row[index]
        )

        if not value:
            continue

        if field in {
            "debit",
            "credit",
            "balance"
        }:

            parsed = parse_amount(
                value
            )

            if parsed is not None:
                transaction[field] = parsed

        else:

            transaction[field] = value

    has_transaction_content = any(
        key in transaction
        for key in {
            "description",
            "debit",
            "credit"
        }
    )

    if not has_transaction_content:
        return None

    return transaction


def extract_transactions(
    tables: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:

    transactions = []

    if not isinstance(
        tables,
        list
    ):
        return transactions

    for table in tables:

        rows = table.get(
            "rows",
            []
        )

        if not isinstance(
            rows,
            list
        ):
            continue

        cleaned_rows = []

        for row in rows:

            if not isinstance(
                row,
                list
            ):
                continue

            cleaned_row = [
                clean_cell(
                    cell
                )
                for cell in row
            ]

            if any(
                cleaned_row
            ):
                cleaned_rows.append(
                    cleaned_row
                )

        header_result = find_header_row(
            cleaned_rows
        )

        if header_result is None:
            continue

        header_index, mapping = (
            header_result
        )

        for row in cleaned_rows[
            header_index + 1:
        ]:

            if row_is_summary(
                row
            ):
                continue

            transaction = build_transaction(
                row,
                mapping
            )

            if transaction is None:
                continue

            transactions.append(
                transaction
            )

    return transactions