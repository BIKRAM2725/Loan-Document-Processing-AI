import re
from typing import Any, Dict, List


MIN_OCR_CONFIDENCE = 0.65


IMPORTANT_KEYWORDS = {
    "name",
    "employee",
    "employee id",
    "father",
    "mother",
    "date of birth",
    "dob",
    "pan",
    "aadhaar",
    "account",
    "bank",
    "salary",
    "gross",
    "net",
    "tax",
    "tds",
    "income",
    "employer",
    "designation",
    "joining",
    "pay period",
    "financial year",
    "assessment year",
    "statement",
    "opening balance",
    "closing balance",
    "total credits",
    "total debits",
    "average balance",
    "gst",
    "turnover",
    "land",
    "crop",
    "farmer"
}


def clean_text(
    value: Any
) -> str:

    if value is None:
        return ""

    text = str(
        value
    ).strip()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text


def normalize_for_match(
    value: str
) -> str:

    value = value.lower()

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip()


def contains_important_keyword(
    text: str
) -> bool:

    normalized = normalize_for_match(
        text
    )

    for keyword in IMPORTANT_KEYWORDS:

        if keyword in normalized:
            return True

    return False


def should_keep_ocr_word(
    word: Dict[str, Any]
) -> bool:

    text = clean_text(
        word.get(
            "text"
        )
    )

    if not text:
        return False

    confidence = word.get(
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

    if confidence >= 0.85:
        return True

    if confidence >= MIN_OCR_CONFIDENCE:

        return contains_important_keyword(
            text
        )

    return False


def extract_selective_bbox(
    word: Dict[str, Any]
) -> List[float] | None:

    bbox = word.get(
        "bbox"
    )

    if not isinstance(
        bbox,
        list
    ):
        return None

    if len(bbox) != 4:
        return None

    try:

        return [
            round(float(value), 2)
            for value in bbox
        ]

    except (
        ValueError,
        TypeError
    ):

        return None


def build_important_ocr(
    ocr: Dict[str, Any]
) -> List[Dict[str, Any]]:

    words = ocr.get(
        "words",
        []
    )

    if not isinstance(
        words,
        list
    ):
        return []

    important_words = []

    for word in words:

        if not isinstance(
            word,
            dict
        ):
            continue

        if not should_keep_ocr_word(
            word
        ):
            continue

        text = clean_text(
            word.get(
                "text"
            )
        )

        confidence = word.get(
            "confidence",
            0.0
        )

        try:

            confidence = round(
                float(confidence),
                4
            )

        except (
            ValueError,
            TypeError
        ):

            confidence = 0.0

        item = {
            "text": text,
            "confidence": confidence
        }

        bbox = extract_selective_bbox(
            word
        )

        if (
            bbox is not None
            and (
                confidence >= 0.90
                or contains_important_keyword(
                    text
                )
            )
        ):

            item["bbox"] = bbox

        important_words.append(
            item
        )

    return important_words


def build_compact_blocks(
    blocks: Any
) -> List[Dict[str, Any]]:

    if not isinstance(
        blocks,
        list
    ):
        return []

    compact_blocks = []

    for block in blocks:

        if not isinstance(
            block,
            dict
        ):
            continue

        text = clean_text(
            block.get(
                "text"
            )
        )

        if not text:
            continue

        block_type = (
            block.get(
                "type"
            )
            or "unknown"
        )

        keep = (
            block_type in {
                "doc_title",
                "paragraph_title",
                "section_header",
                "header",
                "table"
            }
            or contains_important_keyword(
                text
            )
        )

        if not keep:
            continue

        item = {
            "type": block_type,
            "text": text
        }

        bbox = block.get(
            "bbox"
        )

        if (
            isinstance(
                bbox,
                list
            )
            and len(bbox) == 4
        ):

            try:

                item["bbox"] = [
                    round(float(v), 2)
                    for v in bbox
                ]

            except (
                ValueError,
                TypeError
            ):
                pass

        compact_blocks.append(
            item
        )

    return compact_blocks


def parse_table_rows_from_html(
    html: str
) -> List[List[str]]:

    if not html:
        return []

    row_matches = re.findall(
        r"<tr>(.*?)</tr>",
        html,
        flags=re.IGNORECASE | re.DOTALL
    )

    rows = []

    for row in row_matches:

        cell_matches = re.findall(
            r"<t[dh][^>]*>(.*?)</t[dh]>",
            row,
            flags=re.IGNORECASE | re.DOTALL
        )

        cells = []

        for cell in cell_matches:

            cell = re.sub(
                r"<[^>]+>",
                " ",
                cell
            )

            cell = clean_text(
                cell
            )

            if cell:
                cells.append(
                    cell
                )

        if cells:
            rows.append(
                cells
            )

    return rows


def build_compact_tables(
    tables: Any
) -> List[Dict[str, Any]]:

    if not isinstance(
        tables,
        list
    ):
        return []

    compact_tables = []

    for index, table in enumerate(
        tables
    ):

        if not isinstance(
            table,
            dict
        ):
            continue

        html = table.get(
            "html",
            ""
        )

        rows = parse_table_rows_from_html(
            html
        )

        if not rows:
            continue

        compact_tables.append(
            {
                "table_id": table.get(
                    "table_id",
                    index
                ),
                "rows": rows
            }
        )

    return compact_tables


def remove_duplicate_text(
    texts: List[str]
) -> List[str]:

    result = []

    seen = set()

    for text in texts:

        normalized = normalize_for_match(
            text
        )

        if not normalized:
            continue

        if normalized in seen:
            continue

        seen.add(
            normalized
        )

        result.append(
            text
        )

    return result


def build_compact_document_context(
    parser_result: Dict[str, Any]
) -> Dict[str, Any]:

    if not isinstance(
        parser_result,
        dict
    ):
        return {}

    document = parser_result.get(
        "document",
        {}
    )

    preprocessing = parser_result.get(
        "preprocessing",
        {}
    )

    blocks = parser_result.get(
        "blocks",
        []
    )

    ocr = parser_result.get(
        "ocr",
        {}
    )

    tables = parser_result.get(
        "tables",
        []
    )

    compact_blocks = build_compact_blocks(
        blocks
    )

    important_words = build_important_ocr(
        ocr
    )

    important_text = [
        item["text"]
        for item in important_words
    ]

    important_text = remove_duplicate_text(
        important_text
    )

    compact_tables = build_compact_tables(
        tables
    )

    return {
        "document": {
            "width": document.get(
                "width"
            ),
            "height": document.get(
                "height"
            )
        },

        "preprocessing": {
            "orientation": preprocessing.get(
                "orientation"
            )
        },

        "blocks": compact_blocks,

        "important_text": important_text,

        "ocr_evidence": important_words,

        "tables": compact_tables,

        "capabilities": {
            "table_recognition": True,
            "formula_recognition": False,
            "chart_recognition": False
        }
    }