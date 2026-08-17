import json

from services.llm_service import ask_llm


SUMMARY_PROMPT = """
You are a senior banking document review analyst.

Create a concise consistency summary from deterministic document
validation, cross-document validation, and evidence reconciliation.

This is NOT a loan approval decision.

Do NOT decide:
- loan eligibility
- loan approval
- loan rejection

Your task is only to summarize document consistency.

Explain:
- overall consistency
- why the consistency score is high or low
- important matching evidence
- important conflicts
- valid financial period differences
- whether manual review is needed

Rules:

1. Use only supplied evidence.
2. Do not invent facts.
3. Do not change the supplied consistency score.
4. Do not reinterpret deterministic validation results.
5. Formatting differences are not conflicts.
6. Monthly and annual financial values are not conflicts when
   they represent different valid reporting periods.
7. Critical identity or identifier conflicts must be highlighted.
8. Keep the response concise.
9. Return ONLY valid JSON.
10. Do not use markdown or code fences.

Return exactly:

{
  "summary": "",
  "consistency_explanation": "",
  "risk_level": "LOW",
  "manual_review_required": false,
  "key_consistent_evidence": [],
  "key_discrepancies": [],
  "period_differences": []
}

risk_level must be:
LOW
MEDIUM
HIGH

manual_review_required must be boolean.
"""


def clean_json(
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

    if (
        start == -1
        or end == -1
    ):

        return ""

    return response[
        start:end + 1
    ]


def deterministic_fallback(
    cross_validation: dict,
    evidence_reconciliation: dict
) -> dict:

    consistency = (
        evidence_reconciliation.get(
            "consistency",
            {}
        )
        or {}
    )

    conflicts = (
        evidence_reconciliation.get(
            "conflicts",
            []
        )
        or []
    )

    reconciled_data = (
        evidence_reconciliation.get(
            "reconciled_data",
            {}
        )
        or {}
    )

    score = consistency.get(
        "score"
    )

    conflict_fields = consistency.get(
        "conflict_fields",
        0
    )

    review_fields = consistency.get(
        "review_fields",
        0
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

    period_differences = []

    consistent_evidence = []

    for section, fields in (
        reconciled_data.items()
    ):

        if not isinstance(
            fields,
            dict
        ):

            continue

        for field, result in (
            fields.items()
        ):

            if not isinstance(
                result,
                dict
            ):

                continue

            status = result.get(
                "status"
            )

            field_name = (
                f"{section}.{field}"
            )

            if status in {
                "NORMALIZED_MATCH",
                "MASKED_MATCH",
                "CONSISTENT"
            }:

                consistent_evidence.append(
                    field_name
                )

            elif status in {
                "RELATED_DIFFERENT_PERIOD",
                "COMPARISON_NOT_APPLICABLE"
            }:

                period_differences.append(
                    field_name
                )

    if (
        critical_discrepancies > 0
        or conflict_fields > 0
    ):

        risk_level = "HIGH"

    elif (
        high_discrepancies > 0
        or review_fields > 0
    ):

        risk_level = "MEDIUM"

    else:

        risk_level = "LOW"

    manual_review_required = (
        risk_level != "LOW"
        or bool(conflicts)
    )

    if score is None:

        score_text = (
            "The consistency score is not assessable."
        )

    else:

        score_text = (
            f"The consistency score is {score}."
        )

    if conflicts:

        summary = (
            "Document consistency requires review "
            "because conflicting evidence was detected."
        )

    elif risk_level == "MEDIUM":

        summary = (
            "The documents are generally consistent, "
            "but some evidence requires review."
        )

    elif risk_level == "HIGH":

        summary = (
            "Significant document consistency issues "
            "were detected and manual review is required."
        )

    else:

        summary = (
            "The submitted documents show consistent "
            "evidence across the available sources."
        )

    explanation_parts = [
        score_text
    ]

    if consistent_evidence:

        explanation_parts.append(
            "Matching evidence includes: "
            + ", ".join(
                consistent_evidence[:10]
            )
            + "."
        )

    if period_differences:

        explanation_parts.append(
            "Different valid reporting periods were "
            "not treated as direct conflicts for: "
            + ", ".join(
                period_differences[:10]
            )
            + "."
        )

    if conflicts:

        explanation_parts.append(
            f"{len(conflicts)} conflicting evidence item(s) "
            "require attention."
        )

    return {
        "summary": summary,

        "consistency_explanation": (
            " ".join(
                explanation_parts
            )
        ),

        "risk_level": risk_level,

        "manual_review_required": (
            manual_review_required
        ),

        "key_consistent_evidence": (
            consistent_evidence[:10]
        ),

        "key_discrepancies": conflicts[:10],

        "period_differences": (
            period_differences[:10]
        )
    }


def validate_summary(
    result: dict
) -> dict:

    if not isinstance(
        result,
        dict
    ):

        raise ValueError(
            "Summary response must be a JSON object"
        )

    risk_level = str(
        result.get(
            "risk_level",
            "MEDIUM"
        )
    ).upper()

    if risk_level not in {
        "LOW",
        "MEDIUM",
        "HIGH"
    }:

        risk_level = "MEDIUM"

    manual_review_required = result.get(
        "manual_review_required",
        False
    )

    if not isinstance(
        manual_review_required,
        bool
    ):

        manual_review_required = bool(
            manual_review_required
        )

    key_consistent_evidence = result.get(
        "key_consistent_evidence",
        []
    )

    if not isinstance(
        key_consistent_evidence,
        list
    ):

        key_consistent_evidence = []

    key_discrepancies = result.get(
        "key_discrepancies",
        []
    )

    if not isinstance(
        key_discrepancies,
        list
    ):

        key_discrepancies = []

    period_differences = result.get(
        "period_differences",
        []
    )

    if not isinstance(
        period_differences,
        list
    ):

        period_differences = []

    return {
        "summary": str(
            result.get(
                "summary",
                ""
            )
        ).strip(),

        "consistency_explanation": str(
            result.get(
                "consistency_explanation",
                ""
            )
        ).strip(),

        "risk_level": risk_level,

        "manual_review_required": (
            manual_review_required
        ),

        "key_consistent_evidence": (
            key_consistent_evidence
        ),

        "key_discrepancies": (
            key_discrepancies
        ),

        "period_differences": (
            period_differences
        )
    }


def generate_consistency_summary(
    cross_validation: dict,
    evidence_reconciliation: dict
) -> dict:

    cross_validation = (
        cross_validation
        if isinstance(
            cross_validation,
            dict
        )
        else {}
    )

    evidence_reconciliation = (
        evidence_reconciliation
        if isinstance(
            evidence_reconciliation,
            dict
        )
        else {}
    )

    consistency = (
        evidence_reconciliation.get(
            "consistency",
            {}
        )
        or {}
    )

    conflicts = (
        evidence_reconciliation.get(
            "conflicts",
            []
        )
        or []
    )

    reconciled_data = (
        evidence_reconciliation.get(
            "reconciled_data",
            {}
        )
        or {}
    )

    compact_reconciled = {}

    for section, fields in (
        reconciled_data.items()
    ):

        if not isinstance(
            fields,
            dict
        ):

            continue

        compact_reconciled[
            section
        ] = {}

        for field, result in (
            fields.items()
        ):

            if not isinstance(
                result,
                dict
            ):

                continue

            compact_reconciled[
                section
            ][
                field
            ] = {
                "value": result.get(
                    "value"
                ),
                "status": result.get(
                    "status"
                ),
                "confidence": result.get(
                    "confidence"
                ),
                "reason": result.get(
                    "reason",
                    ""
                )
            }

    payload = {
        "cross_validation": {
            "status": cross_validation.get(
                "status"
            ),
            "total_discrepancies": cross_validation.get(
                "total_discrepancies",
                0
            ),
            "critical_discrepancies": cross_validation.get(
                "critical_discrepancies",
                0
            ),
            "high_discrepancies": cross_validation.get(
                "high_discrepancies",
                0
            ),
            "medium_discrepancies": cross_validation.get(
                "medium_discrepancies",
                0
            )
        },

        "consistency": {
            "status": consistency.get(
                "status"
            ),
            "score": consistency.get(
                "score"
            ),
            "comparable_fields": consistency.get(
                "comparable_fields",
                0
            ),
            "consistent_fields": consistency.get(
                "consistent_fields",
                0
            ),
            "review_fields": consistency.get(
                "review_fields",
                0
            ),
            "conflict_fields": consistency.get(
                "conflict_fields",
                0
            ),
            "single_source_fields": consistency.get(
                "single_source_fields",
                0
            ),
            "not_comparable_fields": consistency.get(
                "not_comparable_fields",
                0
            )
        },

        "reconciled_evidence": compact_reconciled,

        "conflicts": conflicts
    }

    prompt = f"""
{SUMMARY_PROMPT}

DOCUMENT CONSISTENCY DATA:

{json.dumps(
    payload,
    ensure_ascii=False,
    separators=(",", ":")
)}
"""

    try:

        response = ask_llm(
            prompt
        )

        cleaned = clean_json(
            response
        )

        if not cleaned:

            return deterministic_fallback(
                cross_validation,
                evidence_reconciliation
            )

        parsed = json.loads(
            cleaned
        )

        return validate_summary(
            parsed
        )

    except Exception as error:

        print(
            "CONSISTENCY SUMMARY LLM ERROR:",
            str(error)
        )

        fallback = deterministic_fallback(
            cross_validation,
            evidence_reconciliation
        )

        fallback[
            "llm_error"
        ] = str(
            error
        )

        return fallback