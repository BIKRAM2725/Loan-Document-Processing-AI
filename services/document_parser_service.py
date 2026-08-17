from typing import Any, Dict, List


def to_python(
    value
):

    if hasattr(
        value,
        "tolist"
    ):
        return value.tolist()

    if hasattr(
        value,
        "item"
    ):

        try:
            return value.item()

        except Exception:
            pass

    return value


def normalize_bbox(
    bbox
) -> List[float]:

    return [
        float(x)
        for x in to_python(
            bbox
        )
    ]


def normalize_text_block(
    block: Dict[str, Any]
) -> Dict[str, Any]:

    return {
        "type": block.get(
            "block_label"
        ),

        "text": str(
            block.get(
                "block_content",
                ""
            )
        ).strip(),

        "bbox": normalize_bbox(
            block.get(
                "block_bbox",
                []
            )
        ),

        "block_id": block.get(
            "block_id"
        ),

        "order": block.get(
            "block_order"
        )
    }


def normalize_ocr(
    result: Dict[str, Any]
) -> Dict[str, Any]:

    ocr_result = result.get(
        "overall_ocr_res",
        {}
    )

    texts = ocr_result.get(
        "rec_texts",
        []
    )

    scores = ocr_result.get(
        "rec_scores",
        []
    )

    boxes = ocr_result.get(
        "rec_boxes",
        []
    )

    words = []

    for index, text in enumerate(
        texts
    ):

        text = str(
            text
        ).strip()

        if not text:
            continue

        score = None
        bbox = None

        if index < len(
            scores
        ):

            try:
                score = float(
                    to_python(
                        scores[index]
                    )
                )

            except (
                ValueError,
                TypeError
            ):
                score = None

        if index < len(
            boxes
        ):

            bbox = normalize_bbox(
                boxes[index]
            )

        words.append(
            {
                "text": text,
                "confidence": score,
                "bbox": bbox
            }
        )

    return {
        "texts": [
            str(text).strip()
            for text in texts
            if str(text).strip()
        ],
        "words": words
    }


def normalize_tables(
    result: Dict[str, Any]
) -> List[Dict[str, Any]]:

    tables = []

    for index, table in enumerate(
        result.get(
            "table_res_list",
            []
        )
    ):

        tables.append(
            {
                "table_id": table.get(
                    "table_id",
                    index
                ),

                "html": table.get(
                    "pred_html",
                    ""
                ),

                "cells": [
                    normalize_bbox(
                        box
                    )
                    for box in table.get(
                        "cell_box_list",
                        []
                    )
                ]
            }
        )

    return tables


def normalize_document_result(
    result
) -> Dict[str, Any]:

    raw = result.json

    data = raw.get(
        "res",
        raw
    )

    parsing_results = data.get(
        "parsing_res_list",
        []
    )

    blocks = [
        normalize_text_block(
            block
        )
        for block in parsing_results
        if (
            block.get(
                "block_content",
                ""
            ).strip()
            or block.get(
                "block_label"
            ) == "image"
        )
    ]

    model_settings = data.get(
        "model_settings",
        {}
    )

    return {
        "document": {
            "file_path": data.get(
                "input_path"
            ),
            "width": data.get(
                "width"
            ),
            "height": data.get(
                "height"
            )
        },

        "preprocessing": {
            "orientation": data.get(
                "doc_preprocessor_res",
                {}
            ).get(
                "angle"
            )
        },

        "blocks": blocks,

        "ocr": normalize_ocr(
            data
        ),

        "tables": normalize_tables(
            data
        ),

        "capabilities": {
            "table_recognition": model_settings.get(
                "use_table_recognition",
                False
            ),

            "formula_recognition": model_settings.get(
                "use_formula_recognition",
                False
            ),

            "chart_recognition": model_settings.get(
                "use_chart_recognition",
                False
            ),

            "region_detection": model_settings.get(
                "use_region_detection",
                False
            )
        }
    }


def normalize_document_results(
    results
) -> List[Dict[str, Any]]:

    return [
        normalize_document_result(
            result
        )
        for result in results
    ]