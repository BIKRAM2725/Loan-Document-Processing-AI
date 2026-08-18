# import json
# import re
# from datetime import datetime
# from difflib import SequenceMatcher
# from typing import Any, Dict, List, Optional

# from services.llm_service import ask_llm


# RECONCILIATION_PROMPT = """
# You are an expert banking evidence reconciliation engine.

# Your task is NOT loan approval.

# You receive structured evidence extracted from multiple documents
# belonging to the same applicant.

# Determine whether evidence is:

# - the same fact
# - the same fact with formatting differences
# - the same concept for different periods
# - related but not directly comparable
# - conflicting
# - insufficient for comparison

# Never treat a numerical difference as a contradiction unless:
# - the semantic concept is the same
# - the unit is compatible
# - the period is compatible

# Examples:

# Monthly gross salary 68000
# vs
# Annual gross salary 780000

# => RELATED_DIFFERENT_PERIOD

# Monthly TDS 800
# vs
# Annual tax deducted 35000

# => RELATED_DIFFERENT_PERIOD

# RahulSharma
# vs
# Rahul Sharma

# => NORMALIZED_MATCH

# Infosys
# vs
# Infosys Limited
# vs
# Infosys Limitd

# => NORMALIZED_MATCH when the evidence supports the same employer

# Rs.
# vs
# INR

# => NORMALIZED_MATCH

# XXXX7890
# vs
# 1234567890

# => MASKED_MATCH when the visible digits match

# SoftwareEngineer
# vs
# Software Engineer

# => NORMALIZED_MATCH

# 10/05/1998
# vs
# 1998-05-10

# => NORMALIZED_MATCH

# July 2026
# vs
# 2025-26

# => COMPARISON_NOT_APPLICABLE when the values represent different
# valid reporting periods rather than contradictory facts

# Rahul Sharma
# vs
# Rohit Das

# => UNRESOLVED_CONFLICT

# PAN ABCDE1234F
# vs
# PAN ABCDE1234G

# => UNRESOLVED_CONFLICT

# Do not invent values.

# canonical_value must come from supplied evidence unless it is a
# deterministic normalization such as currency or income source.

# Allowed statuses:

# CONSISTENT
# NORMALIZED_MATCH
# MASKED_MATCH
# RELATED_DIFFERENT_PERIOD
# COMPARISON_NOT_APPLICABLE
# SINGLE_SOURCE
# UNRESOLVED_CONFLICT

# Return ONLY valid JSON.
# """


# FIELD_WEIGHTS = {
#     "identity.name": 25.0,
#     "identity.date_of_birth": 10.0,
#     "identity.father_name": 5.0,
#     "identity.pan_number": 10.0,
#     "identity.aadhaar_number": 10.0,
#     "employment.employer": 8.0,
#     "employment.employee_id": 3.0,
#     "employment.designation": 4.0,
#     "income.gross_income": 7.0,
#     "income.net_income": 5.0,
#     "income.tax_deducted": 4.0,
#     "banking.account_number": 8.0,
#     "banking.account_holder": 3.0,
#     "banking.currency": 1.0,
#     "tax.gross_salary": 4.0,
#     "tax.taxable_income": 4.0,
#     "tax.tax_deducted": 3.0
# }


# DOCUMENT_SOURCE_WEIGHTS = {
#     "AADHAAR": 1.00,
#     "AADHAAR CARD": 1.00,
#     "PAN": 1.00,
#     "IDENTITY_CARD": 0.95,
#     "IDENTITY CARD": 0.95,
#     "DIGITAL IDENTITY CARD": 0.95,
#     "FORM_16": 0.95,
#     "FORM 16": 0.95,
#     "PAYSLIP": 0.90,
#     "SALARY_SLIP": 0.90,
#     "ACCOUNT_STATEMENT": 0.90,
#     "ACCOUNT STATEMENT": 0.90,
#     "BANK_STATEMENT": 0.90,
#     "BANK STATEMENT": 0.90
# }


# def normalize_text(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     value = str(
#         value
#     ).strip().lower()

#     value = re.sub(
#         r"\s+",
#         " ",
#         value
#     )

#     return value or None


# def normalize_compact(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     value = str(
#         value
#     ).strip().lower()

#     value = re.sub(
#         r"[^a-z0-9]",
#         "",
#         value
#     )

#     return value or None


# def normalize_name(
#     value: Any
# ) -> Optional[str]:

#     return normalize_compact(
#         value
#     )


# def normalize_company(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     value = str(
#         value
#     ).strip().lower()

#     value = re.sub(
#         r"[^a-z0-9\s]",
#         " ",
#         value
#     )

#     words = value.split()

#     suffixes = {
#         "limited",
#         "limitd",
#         "ltd",
#         "private",
#         "pvt",
#         "pvtltd",
#         "llp",
#         "inc",
#         "incorporated",
#         "corporation",
#         "corp",
#         "company",
#         "co"
#     }

#     words = [
#         word
#         for word in words
#         if word not in suffixes
#     ]

#     return "".join(
#         words
#     ) or None


# def normalize_designation(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     value = str(
#         value
#     ).strip().lower()

#     value = re.sub(
#         r"[^a-z0-9]",
#         "",
#         value
#     )

#     return value or None


# def normalize_income_source(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     value = normalize_compact(
#         value
#     )

#     aliases = {
#         "salary": "SALARY",
#         "salaries": "SALARY",
#         "salaryincome": "SALARY",
#         "employment": "SALARY",
#         "employmentincome": "SALARY",
#         "wages": "SALARY",
#         "job": "SALARY"
#     }

#     return aliases.get(
#         value,
#         value.upper()
#     )


# def normalize_pan(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     return re.sub(
#         r"\s+",
#         "",
#         str(value)
#     ).upper()


# def normalize_aadhaar(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     return re.sub(
#         r"\D",
#         "",
#         str(value)
#     ) or None


# def normalize_account(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     return re.sub(
#         r"\s+",
#         "",
#         str(value)
#     ).upper()


# def normalize_currency(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     value = str(
#         value
#     ).strip().upper()

#     aliases = {
#         "INR": "INR",
#         "RS": "INR",
#         "RS.": "INR",
#         "₹": "INR",
#         "RUPEE": "INR",
#         "RUPEES": "INR",
#         "INDIAN RUPEE": "INR",
#         "INDIAN RUPEES": "INR"
#     }

#     return aliases.get(
#         value,
#         value
#     )


# def normalize_date_value(
#     value: Any
# ) -> Optional[str]:

#     if value is None:
#         return None

#     value = str(
#         value
#     ).strip()

#     formats = [
#         "%d/%m/%Y",
#         "%d-%m-%Y",
#         "%Y-%m-%d",
#         "%Y/%m/%d",
#         "%d.%m.%Y",
#         "%d/%m/%y"
#     ]

#     for date_format in formats:

#         try:

#             parsed = datetime.strptime(
#                 value,
#                 date_format
#             )

#             return parsed.strftime(
#                 "%Y-%m-%d"
#             )

#         except ValueError:
#             continue

#     compact = re.sub(
#         r"\s+",
#         "",
#         value
#     )

#     return compact.lower()


# def similarity(
#     first: Any,
#     second: Any
# ) -> float:

#     if not first or not second:
#         return 0.0

#     return SequenceMatcher(
#         None,
#         str(first),
#         str(second)
#     ).ratio()


# def get_document_confidence(
#     document: Dict[str, Any]
# ) -> float:

#     understanding = (
#         document
#         .get(
#             "structured_data",
#             {}
#         )
#         .get(
#             "document_understanding",
#             {}
#         )
#     )

#     if not isinstance(
#         understanding,
#         dict
#     ):
#         return 0.0

#     try:

#         return float(
#             understanding.get(
#                 "confidence",
#                 0.0
#             )
#         )

#     except (
#         ValueError,
#         TypeError
#     ):

#         return 0.0


# def normalize_document_type(
#     document_type: Any
# ) -> str:

#     if document_type is None:
#         return ""

#     value = str(
#         document_type
#     ).strip().upper()

#     aliases = {
#         "AADHAR": "AADHAAR",
#         "AADHAAR CARD": "AADHAAR",
#         "FORM16": "FORM_16",
#         "FORM 16": "FORM_16",
#         "PAY SLIP": "PAYSLIP",
#         "SALARY SLIP": "SALARY_SLIP",
#         "BANK STATEMENT": "BANK_STATEMENT",
#         "ACCOUNT STATEMENT": "ACCOUNT_STATEMENT",
#         "IDENTITY CARD": "IDENTITY_CARD",
#         "DIGITAL IDENTITY CARD": "IDENTITY_CARD"
#     }

#     return aliases.get(
#         value,
#         value
#     )


# def get_source_weight(
#     document: Dict[str, Any]
# ) -> float:

#     document_type = normalize_document_type(
#         document.get(
#             "document_type",
#             ""
#         )
#     )

#     return DOCUMENT_SOURCE_WEIGHTS.get(
#         document_type,
#         0.80
#     )


# def infer_field_period(
#     field: str,
#     document: Dict[str, Any]
# ) -> Dict[str, Any]:

#     structured = (
#         document.get(
#             "structured_data",
#             {}
#         )
#         or {}
#     )

#     if not isinstance(
#         structured,
#         dict
#     ):
#         structured = {}

#     income = (
#         structured.get(
#             "income",
#             {}
#         )
#         or {}
#     )

#     if not isinstance(
#         income,
#         dict
#     ):
#         income = {}

#     tax = (
#         structured.get(
#             "tax",
#             {}
#         )
#         or {}
#     )

#     if not isinstance(
#         tax,
#         dict
#     ):
#         tax = {}

#     banking = (
#         structured.get(
#             "banking",
#             {}
#         )
#         or {}
#     )

#     if not isinstance(
#         banking,
#         dict
#     ):
#         banking = {}

#     document_type = normalize_document_type(
#         document.get(
#             "document_type",
#             ""
#         )
#     )

#     result = {
#         "type": None,
#         "label": None,
#         "granularity": None
#     }

#     income_period = income.get(
#         "income_period"
#     )

#     financial_year = tax.get(
#         "financial_year"
#     )

#     if document_type in {
#         "FORM_16",
#         "TAX"
#     }:

#         if financial_year:

#             result["type"] = "FINANCIAL_YEAR"
#             result["label"] = str(
#                 financial_year
#             )

#     elif income_period:

#         result["type"] = "DOCUMENT_PERIOD"
#         result["label"] = str(
#             income_period
#         )

#     if field in {
#         "monthly_income"
#     }:

#         result["granularity"] = "MONTHLY"

#     elif field in {
#         "annual_income",
#         "gross_salary",
#         "taxable_income",
#         "gross_total_income"
#     }:

#         result["granularity"] = "ANNUAL"

#     elif field in {
#         "gross_income",
#         "net_income"
#     }:

#         if document_type == "PAYSLIP":

#             result["granularity"] = (
#                 "PAYROLL_PERIOD"
#             )

#         elif document_type == "FORM_16":

#             result["granularity"] = "ANNUAL"

#     elif field == "tax_deducted":

#         if document_type == "FORM_16":

#             result["granularity"] = "ANNUAL"

#         elif document_type == "PAYSLIP":

#             result["granularity"] = (
#                 "PAYROLL_PERIOD"
#             )

#     elif field in {
#         "opening_balance",
#         "closing_balance",
#         "average_balance",
#         "total_credits",
#         "total_debits"
#     }:

#         result["granularity"] = (
#             "STATEMENT_PERIOD"
#         )

#     statement_start = banking.get(
#         "statement_start_date"
#     )

#     statement_end = banking.get(
#         "statement_end_date"
#     )

#     if statement_start or statement_end:

#         result["type"] = "STATEMENT_PERIOD"
#         result["start_date"] = (
#             statement_start
#         )
#         result["end_date"] = (
#             statement_end
#         )

#     return result


# def build_evidence(
#     document: Dict[str, Any],
#     section: str,
#     field: str,
#     value: Any
# ) -> Dict[str, Any]:

#     return {
#         "file_name": document.get(
#             "file_name"
#         ),
#         "original_file_name": document.get(
#             "original_file_name"
#         ),
#         "document_type": document.get(
#             "document_type"
#         ),
#         "document_category": document.get(
#             "document_category"
#         ),
#         "section": section,
#         "field": field,
#         "value": value,
#         "document_confidence": (
#             get_document_confidence(
#                 document
#             )
#         ),
#         "source_weight": (
#             get_source_weight(
#                 document
#             )
#         ),
#         "period": infer_field_period(
#             field,
#             document
#         )
#     }


# def collect_evidence(
#     documents: List[Dict[str, Any]]
# ) -> List[Dict[str, Any]]:

#     fields = [
#         ("identity", "name"),
#         ("identity", "father_name"),
#         ("identity", "mother_name"),
#         ("identity", "date_of_birth"),
#         ("identity", "gender"),
#         ("identity", "address"),
#         ("identity", "pan_number"),
#         ("identity", "aadhaar_number"),
#         ("employment", "employer"),
#         ("employment", "employee_id"),
#         ("employment", "designation"),
#         ("employment", "employment_type"),
#         ("employment", "joining_date"),
#         ("income", "income_source"),
#         ("income", "monthly_income"),
#         ("income", "annual_income"),
#         ("income", "gross_income"),
#         ("income", "net_income"),
#         ("income", "tax_deducted"),
#         ("income", "income_period"),
#         ("banking", "bank_name"),
#         ("banking", "account_holder"),
#         ("banking", "account_number"),
#         ("banking", "account_type"),
#         ("banking", "currency"),
#         ("banking", "statement_start_date"),
#         ("banking", "statement_end_date"),
#         ("banking", "opening_balance"),
#         ("banking", "closing_balance"),
#         ("banking", "total_credits"),
#         ("banking", "total_debits"),
#         ("banking", "average_balance"),
#         ("tax", "pan_number"),
#         ("tax", "assessment_year"),
#         ("tax", "financial_year"),
#         ("tax", "gross_total_income"),
#         ("tax", "gross_salary"),
#         ("tax", "taxable_income"),
#         ("tax", "tax_deducted")
#     ]

#     evidence = []

#     for document in documents:

#         structured = (
#             document.get(
#                 "structured_data",
#                 {}
#             )
#             or {}
#         )

#         if not isinstance(
#             structured,
#             dict
#         ):
#             continue

#         for section, field in fields:

#             section_data = (
#                 structured.get(
#                     section,
#                     {}
#                 )
#                 or {}
#             )

#             if not isinstance(
#                 section_data,
#                 dict
#             ):
#                 continue

#             value = section_data.get(
#                 field
#             )

#             if value is None or value == "":
#                 continue

#             evidence.append(
#                 build_evidence(
#                     document,
#                     section,
#                     field,
#                     value
#                 )
#             )

#     return evidence


# def group_evidence(
#     evidence: List[Dict[str, Any]]
# ) -> Dict[str, List[Dict[str, Any]]]:

#     groups = {}

#     for item in evidence:

#         key = (
#             f"{item['section']}."
#             f"{item['field']}"
#         )

#         groups.setdefault(
#             key,
#             []
#         ).append(
#             item
#         )

#     return groups


# def all_values_equal(
#     values: List[Any],
#     normalizer
# ) -> bool:

#     normalized = [
#         normalizer(
#             value
#         )
#         for value in values
#     ]

#     if not normalized:
#         return False

#     if any(
#         value is None
#         for value in normalized
#     ):
#         return False

#     return len(
#         set(normalized)
#     ) == 1


# def periods_differ(
#     evidence: List[Dict[str, Any]]
# ) -> bool:

#     periods = []

#     for item in evidence:

#         period = (
#             item.get(
#                 "period",
#                 {}
#             )
#             or {}
#         )

#         period_type = period.get(
#             "type"
#         )

#         granularity = period.get(
#             "granularity"
#         )

#         label = period.get(
#             "label"
#         )

#         periods.append(
#             (
#                 period_type,
#                 granularity,
#                 label
#             )
#         )

#     if len(
#         periods
#     ) < 2:

#         return False

#     return len(
#         set(
#             periods
#         )
#     ) > 1


# def has_mixed_financial_granularity(
#     evidence: List[Dict[str, Any]]
# ) -> bool:

#     granularities = {
#         (
#             item.get(
#                 "period",
#                 {}
#             )
#             or {}
#         ).get(
#             "granularity"
#         )
#         for item in evidence
#     }

#     granularities.discard(
#         None
#     )

#     return len(
#         granularities
#     ) > 1


# def deterministic_relation(
#     field_key: str,
#     evidence: List[Dict[str, Any]]
# ) -> Optional[Dict[str, Any]]:

#     if len(evidence) < 2:
#         return None

#     field = field_key.split(
#         "."
#     )[-1]

#     values = [
#         item["value"]
#         for item in evidence
#     ]

#     if field == "date_of_birth":

#         if all_values_equal(
#             values,
#             normalize_date_value
#         ):

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Dates of birth match after "
#                     "date normalization."
#                 )
#             }

#         return {
#             "status": "UNRESOLVED_CONFLICT",
#             "canonical_value": None,
#             "confidence": 0.0,
#             "reason": (
#                 "Different dates of birth were found."
#             )
#         }

#     if field == "designation":

#         if all_values_equal(
#             values,
#             normalize_designation
#         ):

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Designation values match after "
#                     "normalization."
#                 )
#             }

#         normalized = [
#             normalize_designation(
#                 value
#             )
#             for value in values
#         ]

#         scores = []

#         first_value = normalized[0]

#         for current in normalized[1:]:

#             scores.append(
#                 similarity(
#                     first_value,
#                     current
#                 )
#             )

#         if (
#             scores
#             and min(scores) >= 0.90
#         ):

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": round(
#                     min(scores),
#                     4
#                 ),
#                 "reason": (
#                     "Designation values are highly "
#                     "similar after normalization."
#                 )
#             }

#         return None

#     if field == "pan_number":

#         normalized = [
#             normalize_pan(
#                 value
#             )
#             for value in values
#         ]

#         if len(
#             set(normalized)
#         ) == 1:

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "PAN values match after normalization."
#                 )
#             }

#         return {
#             "status": "UNRESOLVED_CONFLICT",
#             "canonical_value": None,
#             "confidence": 0.0,
#             "reason": (
#                 "Different PAN values were found."
#             )
#         }

#     if field == "aadhaar_number":

#         normalized = [
#             normalize_aadhaar(
#                 value
#             )
#             for value in values
#         ]

#         if len(
#             set(normalized)
#         ) == 1:

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Aadhaar values match after normalization."
#                 )
#             }

#         return {
#             "status": "UNRESOLVED_CONFLICT",
#             "canonical_value": None,
#             "confidence": 0.0,
#             "reason": (
#                 "Different Aadhaar values were found."
#             )
#         }

#     if field == "account_number":

#         normalized = [
#             normalize_account(
#                 value
#             )
#             for value in values
#         ]

#         if len(
#             set(normalized)
#         ) == 1:

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Account numbers match."
#                 )
#             }

#         masked_values = [
#             value
#             for value in normalized
#             if "X" in value or "*" in value
#         ]

#         full_values = [
#             value
#             for value in normalized
#             if "X" not in value
#             and "*" not in value
#         ]

#         for masked in masked_values:

#             visible = re.sub(
#                 r"[^0-9]",
#                 "",
#                 masked
#             )

#             if not visible:
#                 continue

#             for full in full_values:

#                 if full.endswith(
#                     visible
#                 ):

#                     return {
#                         "status": "MASKED_MATCH",
#                         "canonical_value": full,
#                         "confidence": 0.98,
#                         "reason": (
#                             "Masked and full account numbers "
#                             "share the same visible digits."
#                         )
#                     }

#         return {
#             "status": "UNRESOLVED_CONFLICT",
#             "canonical_value": None,
#             "confidence": 0.0,
#             "reason": (
#                 "Bank account identifiers conflict."
#             )
#         }

#     if field == "currency":

#         normalized = [
#             normalize_currency(
#                 value
#             )
#             for value in values
#         ]

#         if len(
#             set(normalized)
#         ) == 1:

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": normalized[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Currency representations are equivalent."
#                 )
#             }

#     if field == "income_source":

#         normalized = [
#             normalize_income_source(
#                 value
#             )
#             for value in values
#         ]

#         if len(
#             set(normalized)
#         ) == 1:

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": normalized[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Income source labels are equivalent."
#                 )
#             }

#     if field in {
#         "name",
#         "father_name",
#         "mother_name",
#         "account_holder"
#     }:

#         normalized = [
#             normalize_name(
#                 value
#             )
#             for value in values
#         ]

#         if len(
#             set(normalized)
#         ) == 1:

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Text values match after normalization."
#                 )
#             }

#         scores = [
#             similarity(
#                 normalized[0],
#                 current
#             )
#             for current in normalized[1:]
#         ]

#         if (
#             scores
#             and min(scores) >= 0.90
#         ):

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": round(
#                     min(scores),
#                     4
#                 ),
#                 "reason": (
#                     "Names are highly similar."
#                 )
#             }

#         return {
#             "status": "UNRESOLVED_CONFLICT",
#             "canonical_value": None,
#             "confidence": 0.0,
#             "reason": (
#                 "Different identity text values were found."
#             )
#         }

#     if field == "employer":

#         normalized = [
#             normalize_company(
#                 value
#             )
#             for value in values
#         ]

#         if len(
#             set(normalized)
#         ) == 1:

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Employer names normalize to one entity."
#                 )
#             }

#         scores = [
#             similarity(
#                 normalized[0],
#                 current
#             )
#             for current in normalized[1:]
#         ]

#         if (
#             scores
#             and min(scores) >= 0.82
#         ):

#             return {
#                 "status": "NORMALIZED_MATCH",
#                 "canonical_value": values[0],
#                 "confidence": round(
#                     min(scores),
#                     4
#                 ),
#                 "reason": (
#                     "Employer names are highly similar."
#                 )
#             }

#     if field in {
#         "gross_income",
#         "tax_deducted",
#         "net_income"
#     }:

#         if has_mixed_financial_granularity(
#             evidence
#         ) or periods_differ(
#             evidence
#         ):

#             return {
#                 "status": "RELATED_DIFFERENT_PERIOD",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Values represent the same financial "
#                     "concept across different valid periods "
#                     "or reporting granularities."
#                 )
#             }

#         return None

#     if field == "income_period":

#         if periods_differ(
#             evidence
#         ):

#             return {
#                 "status": "COMPARISON_NOT_APPLICABLE",
#                 "canonical_value": values[0],
#                 "confidence": 1.0,
#                 "reason": (
#                     "Documents report valid but different "
#                     "financial periods and should not be "
#                     "compared as conflicting values."
#                 )
#             }

#         return None

#     return None


# def build_llm_payload(
#     groups: Dict[str, List[Dict[str, Any]]]
# ) -> Dict[str, Any]:

#     payload = {}

#     for field_key, evidence in groups.items():

#         if len(evidence) < 2:
#             continue

#         payload[field_key] = {
#             "evidence": [
#                 {
#                     "value": item["value"],
#                     "document_type": item[
#                         "document_type"
#                     ],
#                     "document_category": item[
#                         "document_category"
#                     ],
#                     "document_confidence": item[
#                         "document_confidence"
#                     ],
#                     "source_weight": item[
#                         "source_weight"
#                     ],
#                     "period": item["period"]
#                 }
#                 for item in evidence
#             ]
#         }

#     return payload


# def call_llm_reconciliation(
#     groups: Dict[str, List[Dict[str, Any]]]
# ) -> Dict[str, Any]:

#     payload = build_llm_payload(
#         groups
#     )

#     if not payload:
#         return {}

#     prompt = f"""
# {RECONCILIATION_PROMPT}

# Pay special attention to:

# - semantic field meaning
# - document type
# - financial period
# - granularity
# - currency
# - masked identifiers
# - source reliability
# - exact date normalization
# - designation normalization
# - monthly versus annual financial values

# Do NOT classify values from different financial periods
# as contradictions.

# Input:

# {json.dumps(
#     payload,
#     ensure_ascii=False,
#     separators=(",", ":")
# )}

# Return ONLY:

# {{
#   "fields": {{
#     "section.field": {{
#       "status": "CONSISTENT",
#       "canonical_value": null,
#       "confidence": 0.0,
#       "reason": "",
#       "comparable": true
#     }}
#   }}
# }}
# """

#     try:

#         response = ask_llm(
#             prompt
#         )

#         response = response.strip()

#         response = response.replace(
#             "```json",
#             ""
#         )

#         response = response.replace(
#             "```",
#             ""
#         )

#         start = response.find(
#             "{"
#         )

#         end = response.rfind(
#             "}"
#         )

#         if (
#             start == -1
#             or end == -1
#         ):
#             return {}

#         parsed = json.loads(
#             response[
#                 start:end + 1
#             ]
#         )

#         return (
#             parsed
#             if isinstance(
#                 parsed,
#                 dict
#             )
#             else {}
#         )

#     except Exception as error:

#         print(
#             "RECONCILIATION LLM ERROR:",
#             str(error)
#         )

#         return {}


# def values_match(
#     field: str,
#     first: Any,
#     second: Any
# ) -> tuple[bool, float]:

#     if first is None or second is None:
#         return False, 0.0

#     if field == "date_of_birth":

#         first_value = (
#             normalize_date_value(
#                 first
#             )
#         )

#         second_value = (
#             normalize_date_value(
#                 second
#             )
#         )

#         return (
#             first_value == second_value,
#             1.0
#             if first_value == second_value
#             else 0.0
#         )

#     if field == "designation":

#         first_value = (
#             normalize_designation(
#                 first
#             )
#         )

#         second_value = (
#             normalize_designation(
#                 second
#             )
#         )

#         if first_value == second_value:

#             return True, 1.0

#         score = similarity(
#             first_value,
#             second_value
#         )

#         return (
#             score >= 0.90,
#             score
#         )

#     if field == "pan_number":

#         first_value = normalize_pan(
#             first
#         )

#         second_value = normalize_pan(
#             second
#         )

#         return (
#             first_value == second_value,
#             1.0
#             if first_value == second_value
#             else 0.0
#         )

#     if field == "aadhaar_number":

#         first_value = normalize_aadhaar(
#             first
#         )

#         second_value = normalize_aadhaar(
#             second
#         )

#         return (
#             first_value == second_value,
#             1.0
#             if first_value == second_value
#             else 0.0
#         )

#     if field == "account_number":

#         first_value = normalize_account(
#             first
#         )

#         second_value = normalize_account(
#             second
#         )

#         if first_value == second_value:
#             return True, 1.0

#         first_masked = (
#             "X" in first_value
#             or "*" in first_value
#         )

#         second_masked = (
#             "X" in second_value
#             or "*" in second_value
#         )

#         if first_masked and not second_masked:

#             visible = re.sub(
#                 r"[^0-9]",
#                 "",
#                 first_value
#             )

#             if (
#                 visible
#                 and second_value.endswith(
#                     visible
#                 )
#             ):
#                 return True, 0.98

#         if second_masked and not first_masked:

#             visible = re.sub(
#                 r"[^0-9]",
#                 "",
#                 second_value
#             )

#             if (
#                 visible
#                 and first_value.endswith(
#                     visible
#                 )
#             ):
#                 return True, 0.98

#         return False, 0.0

#     if field == "currency":

#         first_value = normalize_currency(
#             first
#         )

#         second_value = normalize_currency(
#             second
#         )

#     elif field == "income_source":

#         first_value = normalize_income_source(
#             first
#         )

#         second_value = normalize_income_source(
#             second
#         )

#     elif field == "employer":

#         first_value = normalize_company(
#             first
#         )

#         second_value = normalize_company(
#             second
#         )

#     elif field in {
#         "name",
#         "father_name",
#         "mother_name",
#         "account_holder"
#     }:

#         first_value = normalize_name(
#             first
#         )

#         second_value = normalize_name(
#             second
#         )

#     else:

#         first_value = normalize_text(
#             first
#         )

#         second_value = normalize_text(
#             second
#         )

#     if first_value == second_value:

#         return True, 1.0

#     score = similarity(
#         first_value,
#         second_value
#     )

#     if field == "employer":

#         return (
#             score >= 0.82,
#             score
#         )

#     if field in {
#         "name",
#         "father_name",
#         "mother_name",
#         "account_holder"
#     }:

#         return (
#             score >= 0.90,
#             score
#         )

#     return (
#         score >= 0.95,
#         score
#     )


# def canonical_value_supported(
#     field: str,
#     canonical_value: Any,
#     evidence: List[Dict[str, Any]]
# ) -> bool:

#     if canonical_value is None:
#         return False

#     if field == "currency":

#         normalized = normalize_currency(
#             canonical_value
#         )

#         return any(
#             normalize_currency(
#                 item["value"]
#             ) == normalized
#             for item in evidence
#         )

#     if field == "income_source":

#         normalized = normalize_income_source(
#             canonical_value
#         )

#         return any(
#             normalize_income_source(
#                 item["value"]
#             ) == normalized
#             for item in evidence
#         )

#     return any(
#         values_match(
#             field,
#             canonical_value,
#             item["value"]
#         )[0]
#         for item in evidence
#     )


# def deterministic_verify(
#     field_key: str,
#     evidence: List[Dict[str, Any]],
#     llm_result: Dict[str, Any]
# ) -> Dict[str, Any]:

#     field = field_key.split(
#         "."
#     )[-1]

#     deterministic = deterministic_relation(
#         field_key,
#         evidence
#     )

#     if deterministic:
#         return deterministic

#     if len(evidence) == 1:

#         return {
#             "status": "SINGLE_SOURCE",
#             "canonical_value": evidence[0][
#                 "value"
#             ],
#             "confidence": evidence[0][
#                 "document_confidence"
#             ],
#             "reason": (
#                 "Only one source contains this field."
#             )
#         }

#     status = (
#         llm_result.get(
#             "status"
#         )
#         if isinstance(
#             llm_result,
#             dict
#         )
#         else None
#     )

#     canonical_value = (
#         llm_result.get(
#             "canonical_value"
#         )
#         if isinstance(
#             llm_result,
#             dict
#         )
#         else None
#     )

#     comparable = (
#         llm_result.get(
#             "comparable",
#             True
#         )
#         if isinstance(
#             llm_result,
#             dict
#         )
#         else True
#     )

#     reason = (
#         llm_result.get(
#             "reason",
#             ""
#         )
#         if isinstance(
#             llm_result,
#             dict
#         )
#         else ""
#     )

#     try:

#         confidence = float(
#             llm_result.get(
#                 "confidence",
#                 0.0
#             )
#         )

#     except (
#         ValueError,
#         TypeError,
#         AttributeError
#     ):

#         confidence = 0.0

#     confidence = max(
#         0.0,
#         min(
#             1.0,
#             confidence
#         )
#     )

#     allowed_statuses = {
#         "CONSISTENT",
#         "NORMALIZED_MATCH",
#         "MASKED_MATCH",
#         "RELATED_DIFFERENT_PERIOD",
#         "COMPARISON_NOT_APPLICABLE",
#         "SINGLE_SOURCE",
#         "UNRESOLVED_CONFLICT"
#     }

#     if not comparable:

#         return {
#             "status": "COMPARISON_NOT_APPLICABLE",
#             "canonical_value": canonical_value,
#             "confidence": confidence,
#             "reason": (
#                 reason
#                 or
#                 "Evidence is not directly comparable."
#             )
#         }

#     if status not in allowed_statuses:

#         return {
#             "status": "UNRESOLVED_CONFLICT",
#             "canonical_value": None,
#             "confidence": 0.0,
#             "reason": (
#                 "LLM could not provide a valid reconciliation "
#                 "result after deterministic checks."
#             )
#         }

#     if status in {
#         "CONSISTENT",
#         "NORMALIZED_MATCH",
#         "MASKED_MATCH"
#     }:

#         if not canonical_value_supported(
#             field,
#             canonical_value,
#             evidence
#         ):

#             return {
#                 "status": "UNRESOLVED_CONFLICT",
#                 "canonical_value": None,
#                 "confidence": 0.0,
#                 "reason": (
#                     "LLM selected a canonical value that is "
#                     "not supported by the evidence."
#                 )
#             }

#     if status == "RELATED_DIFFERENT_PERIOD":

#         return {
#             "status": status,
#             "canonical_value": canonical_value,
#             "confidence": confidence,
#             "reason": (
#                 reason
#                 or
#                 "Values refer to different valid financial "
#                 "periods or reporting granularities."
#             )
#         }

#     if status == "COMPARISON_NOT_APPLICABLE":

#         return {
#             "status": status,
#             "canonical_value": canonical_value,
#             "confidence": confidence,
#             "reason": (
#                 reason
#                 or
#                 "Evidence is valid but not directly comparable."
#             )
#         }

#     return {
#         "status": status,
#         "canonical_value": canonical_value,
#         "confidence": confidence,
#         "reason": reason
#     }


# def reconcile_field(
#     field_key: str,
#     evidence: List[Dict[str, Any]],
#     llm_fields: Dict[str, Any]
# ) -> Dict[str, Any]:

#     if not evidence:

#         return {
#             "value": None,
#             "status": "NO_EVIDENCE",
#             "confidence": 0.0,
#             "supporting_documents": [],
#             "conflicting_evidence": [],
#             "evidence": []
#         }

#     if len(evidence) == 1:

#         item = evidence[0]

#         return {
#             "value": item["value"],
#             "status": "SINGLE_SOURCE",
#             "confidence": item[
#                 "document_confidence"
#             ],
#             "supporting_documents": [
#                 item["file_name"]
#             ],
#             "conflicting_evidence": [],
#             "evidence": evidence
#         }

#     llm_result = (
#         llm_fields.get(
#             field_key,
#             {}
#         )
#         if isinstance(
#             llm_fields,
#             dict
#         )
#         else {}
#     )

#     verified = deterministic_verify(
#         field_key,
#         evidence,
#         llm_result
#     )

#     status = verified[
#         "status"
#     ]

#     canonical_value = verified.get(
#         "canonical_value"
#     )

#     supporting_documents = []
#     conflicting_evidence = []

#     field = field_key.split(
#         "."
#     )[-1]

#     if status in {
#         "CONSISTENT",
#         "NORMALIZED_MATCH",
#         "MASKED_MATCH"
#     }:

#         for item in evidence:

#             if values_match(
#                 field,
#                 canonical_value,
#                 item["value"]
#             )[0]:

#                 supporting_documents.append(
#                     item["file_name"]
#                 )

#             else:

#                 conflicting_evidence.append(
#                     item
#                 )

#     elif status in {
#         "RELATED_DIFFERENT_PERIOD",
#         "COMPARISON_NOT_APPLICABLE"
#     }:

#         supporting_documents = [
#             item["file_name"]
#             for item in evidence
#         ]

#     elif status == "UNRESOLVED_CONFLICT":

#         for item in evidence:

#             if (
#                 canonical_value is not None
#                 and values_match(
#                     field,
#                     canonical_value,
#                     item["value"]
#                 )[0]
#             ):

#                 supporting_documents.append(
#                     item["file_name"]
#                 )

#             else:

#                 conflicting_evidence.append(
#                     item
#                 )

#     if (
#         canonical_value is None
#         and evidence
#         and status not in {
#             "UNRESOLVED_CONFLICT"
#         }
#     ):

#         canonical_value = (
#             evidence[0]["value"]
#         )

#     return {
#         "value": canonical_value,
#         "status": status,
#         "confidence": round(
#             float(
#                 verified.get(
#                     "confidence",
#                     0.0
#                 )
#             ),
#             4
#         ),
#         "reason": verified.get(
#             "reason",
#             ""
#         ),
#         "supporting_documents": (
#             supporting_documents
#         ),
#         "conflicting_evidence": (
#             conflicting_evidence
#         ),
#         "evidence": evidence
#     }


# def calculate_weighted_score(
#     reconciled_data: Dict[str, Any]
# ) -> Dict[str, Any]:

#     weighted_total = 0.0
#     weight_total = 0.0

#     comparable_fields = 0
#     consistent_fields = 0
#     review_fields = 0
#     conflict_fields = 0
#     single_source_fields = 0
#     not_comparable_fields = 0

#     for section, section_data in (
#         reconciled_data.items()
#     ):

#         if not isinstance(
#             section_data,
#             dict
#         ):
#             continue

#         for field, result in (
#             section_data.items()
#         ):

#             if not isinstance(
#                 result,
#                 dict
#             ):
#                 continue

#             status = result.get(
#                 "status"
#             )

#             field_key = (
#                 f"{section}.{field}"
#             )

#             weight = FIELD_WEIGHTS.get(
#                 field_key,
#                 1.0
#             )

#             if status == "NO_EVIDENCE":
#                 continue

#             if status == "SINGLE_SOURCE":

#                 single_source_fields += 1
#                 continue

#             if status in {
#                 "RELATED_DIFFERENT_PERIOD",
#                 "COMPARISON_NOT_APPLICABLE"
#             }:

#                 not_comparable_fields += 1
#                 continue

#             comparable_fields += 1
#             weight_total += weight

#             if status in {
#                 "CONSISTENT",
#                 "NORMALIZED_MATCH",
#                 "MASKED_MATCH"
#             }:

#                 weighted_total += weight
#                 consistent_fields += 1

#             elif status == "UNRESOLVED_CONFLICT":

#                 conflict_fields += 1

#             else:

#                 try:

#                     confidence = float(
#                         result.get(
#                             "confidence",
#                             0.0
#                         )
#                     )

#                 except (
#                     ValueError,
#                     TypeError
#                 ):

#                     confidence = 0.0

#                 weighted_total += (
#                     weight
#                     * max(
#                         0.0,
#                         min(
#                             1.0,
#                             confidence
#                         )
#                     )
#                 )

#                 review_fields += 1

#     if comparable_fields == 0:

#         return {
#             "score": None,
#             "status": "NOT_ASSESSABLE",
#             "weighted_fields": 0.0,
#             "comparable_fields": 0,
#             "consistent_fields": 0,
#             "review_fields": 0,
#             "conflict_fields": 0,
#             "single_source_fields": (
#                 single_source_fields
#             ),
#             "not_comparable_fields": (
#                 not_comparable_fields
#             )
#         }

#     score = (
#         weighted_total
#         / weight_total
#     ) * 100

#     if conflict_fields > 0 and score < 60:

#         status = "INCONSISTENT"

#     elif conflict_fields > 0:

#         status = "REVIEW"

#     elif score >= 95:

#         status = "CONSISTENT"

#     elif score >= 80:

#         status = "MOSTLY_CONSISTENT"

#     elif score >= 60:

#         status = "REVIEW"

#     else:

#         status = "INCONSISTENT"

#     return {
#         "score": round(
#             score,
#             2
#         ),
#         "status": status,
#         "weighted_fields": round(
#             weight_total,
#             2
#         ),
#         "comparable_fields": (
#             comparable_fields
#         ),
#         "consistent_fields": (
#             consistent_fields
#         ),
#         "review_fields": (
#             review_fields
#         ),
#         "conflict_fields": (
#             conflict_fields
#         ),
#         "single_source_fields": (
#             single_source_fields
#         ),
#         "not_comparable_fields": (
#             not_comparable_fields
#         )
#     }


# def collect_conflicts(
#     reconciled_data: Dict[str, Any]
# ) -> List[Dict[str, Any]]:

#     conflicts = []

#     for section, section_data in (
#         reconciled_data.items()
#     ):

#         if not isinstance(
#             section_data,
#             dict
#         ):
#             continue

#         for field, result in (
#             section_data.items()
#         ):

#             if result.get(
#                 "status"
#             ) != "UNRESOLVED_CONFLICT":

#                 continue

#             if field in {
#                 "pan_number",
#                 "aadhaar_number",
#                 "account_number"
#             }:

#                 severity = "CRITICAL"

#             elif field in {
#                 "name",
#                 "date_of_birth",
#                 "father_name"
#             }:

#                 severity = "HIGH"

#             else:

#                 severity = "MEDIUM"

#             conflicts.append(
#                 {
#                     "section": section,
#                     "field": field,
#                     "severity": severity,
#                     "canonical_value": result.get(
#                         "value"
#                     ),
#                     "supporting_documents": (
#                         result.get(
#                             "supporting_documents",
#                             []
#                         )
#                     ),
#                     "conflicting_evidence": (
#                         result.get(
#                             "conflicting_evidence",
#                             []
#                         )
#                     ),
#                     "reason": result.get(
#                         "reason",
#                         ""
#                     )
#                 }
#             )

#     return conflicts


# def reconcile_documents(
#     documents: List[Dict[str, Any]]
# ) -> Dict[str, Any]:

#     if not documents:

#         return {
#             "status": "NO_EVIDENCE",
#             "consistency": {
#                 "score": None,
#                 "status": "NOT_ASSESSABLE"
#             },
#             "reconciled_data": {},
#             "conflicts": [],
#             "llm_reconciliation": {
#                 "used": False
#             }
#         }

#     evidence = collect_evidence(
#         documents
#     )

#     groups = group_evidence(
#         evidence
#     )

#     llm_response = (
#         call_llm_reconciliation(
#             groups
#         )
#     )

#     llm_fields = (
#         llm_response.get(
#             "fields",
#             {}
#         )
#         if isinstance(
#             llm_response,
#             dict
#         )
#         else {}
#     )

#     reconciled_data = {}

#     for field_key, field_evidence in (
#         groups.items()
#     ):

#         section, field = field_key.split(
#             ".",
#             1
#         )

#         reconciled_data.setdefault(
#             section,
#             {}
#         )[field] = reconcile_field(
#             field_key,
#             field_evidence,
#             llm_fields
#         )

#     consistency = calculate_weighted_score(
#         reconciled_data
#     )

#     conflicts = collect_conflicts(
#         reconciled_data
#     )

#     if conflicts:

#         status = "REVIEW"

#     else:

#         status = consistency[
#             "status"
#         ]

#     return {
#         "status": status,
#         "consistency": consistency,
#         "reconciled_data": reconciled_data,
#         "conflicts": conflicts,
#         "llm_reconciliation": {
#             "used": bool(
#                 llm_response
#             )
#         }
#     }





import json
import re
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional

from services.llm_service import ask_llm


RECONCILIATION_PROMPT = """
You are an expert banking evidence reconciliation engine.

Your task is NOT loan approval.

You receive structured evidence extracted from multiple documents
belonging to the same applicant.

Determine whether evidence is:

- the same fact
- the same fact with formatting differences
- the same concept for different periods
- related but not directly comparable
- conflicting
- insufficient for comparison

Never treat a numerical difference as a contradiction unless:
- the semantic concept is the same
- the unit is compatible
- the period is compatible

Examples:

Monthly gross salary 68000
vs
Annual gross salary 780000

=> RELATED_DIFFERENT_PERIOD

Monthly TDS 800
vs
Annual tax deducted 35000

=> RELATED_DIFFERENT_PERIOD

RahulSharma
vs
Rahul Sharma

=> NORMALIZED_MATCH

Infosys
vs
Infosys Limited
vs
Infosys Limitd

=> NORMALIZED_MATCH when the evidence supports the same employer

Rs.
vs
INR

=> NORMALIZED_MATCH

XXXX7890
vs
1234567890

=> MASKED_MATCH when the visible digits match

SoftwareEngineer
vs
Software Engineer

=> NORMALIZED_MATCH

10/05/1998
vs
1998-05-10

=> NORMALIZED_MATCH

July 2026
vs
2025-26

=> COMPARISON_NOT_APPLICABLE when the values represent different
valid reporting periods rather than contradictory facts

Rahul Sharma
vs
Rohit Das

=> UNRESOLVED_CONFLICT

PAN ABCDE1234F
vs
PAN ABCDE1234G

=> UNRESOLVED_CONFLICT

Do not invent values.

canonical_value must come from supplied evidence unless it is a
deterministic normalization such as currency or income source.

Allowed statuses:

CONSISTENT
NORMALIZED_MATCH
MASKED_MATCH
RELATED_DIFFERENT_PERIOD
COMPARISON_NOT_APPLICABLE
SINGLE_SOURCE
UNRESOLVED_CONFLICT

Return ONLY valid JSON.
"""


FIELD_WEIGHTS = {
    "identity.name": 25.0,
    "identity.date_of_birth": 10.0,
    "identity.father_name": 5.0,
    "identity.pan_number": 10.0,
    "identity.aadhaar_number": 10.0,
    "employment.employer": 8.0,
    "employment.employee_id": 3.0,
    "employment.designation": 4.0,
    "income.gross_income": 7.0,
    "income.net_income": 5.0,
    "income.tax_deducted": 4.0,
    "banking.account_number": 8.0,
    "banking.account_holder": 3.0,
    "banking.currency": 1.0,
    "tax.gross_salary": 4.0,
    "tax.taxable_income": 4.0,
    "tax.tax_deducted": 3.0
}


DOCUMENT_SOURCE_WEIGHTS = {
    "AADHAAR": 1.00,
    "AADHAAR CARD": 1.00,
    "PAN": 1.00,
    "IDENTITY_CARD": 0.95,
    "IDENTITY CARD": 0.95,
    "DIGITAL IDENTITY CARD": 0.95,
    "FORM_16": 0.95,
    "FORM 16": 0.95,
    "PAYSLIP": 0.90,
    "SALARY_SLIP": 0.90,
    "ACCOUNT_STATEMENT": 0.90,
    "ACCOUNT STATEMENT": 0.90,
    "BANK_STATEMENT": 0.90,
    "BANK STATEMENT": 0.90
}


def normalize_text(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(
        value
    ).strip().lower()

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value or None


def normalize_compact(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(
        value
    ).strip().lower()

    value = re.sub(
        r"[^a-z0-9]",
        "",
        value
    )

    return value or None


def normalize_name(
    value: Any
) -> Optional[str]:

    return normalize_compact(
        value
    )


def normalize_company(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(
        value
    ).strip().lower()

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

    return "".join(
        words
    ) or None


def normalize_designation(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(
        value
    ).strip().lower()

    value = re.sub(
        r"[^a-z0-9]",
        "",
        value
    )

    return value or None


def normalize_income_source(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = normalize_compact(
        value
    )

    aliases = {
        "salary": "SALARY",
        "salaries": "SALARY",
        "salaryincome": "SALARY",
        "employment": "SALARY",
        "employmentincome": "SALARY",
        "wages": "SALARY",
        "job": "SALARY"
    }

    return aliases.get(
        value,
        value.upper()
    )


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


def normalize_currency(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(
        value
    ).strip().upper()

    aliases = {
        "INR": "INR",
        "RS": "INR",
        "RS.": "INR",
        "₹": "INR",
        "RUPEE": "INR",
        "RUPEES": "INR",
        "INDIAN RUPEE": "INR",
        "INDIAN RUPEES": "INR"
    }

    return aliases.get(
        value,
        value
    )


def normalize_date_value(
    value: Any
) -> Optional[str]:

    if value is None:
        return None

    value = str(
        value
    ).strip()

    formats = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d.%m.%Y",
        "%d/%m/%y"
    ]

    for date_format in formats:

        try:

            parsed = datetime.strptime(
                value,
                date_format
            )

            return parsed.strftime(
                "%Y-%m-%d"
            )

        except ValueError:
            continue

    compact = re.sub(
        r"\s+",
        "",
        value
    )

    return compact.lower()


def similarity(
    first: Any,
    second: Any
) -> float:

    if not first or not second:
        return 0.0

    return SequenceMatcher(
        None,
        str(first),
        str(second)
    ).ratio()


def get_document_confidence(
    document: Dict[str, Any]
) -> float:

    understanding = (
        document
        .get(
            "structured_data",
            {}
        )
        .get(
            "document_understanding",
            {}
        )
    )

    if not isinstance(
        understanding,
        dict
    ):
        return 0.0

    try:

        return float(
            understanding.get(
                "confidence",
                0.0
            )
        )

    except (
        ValueError,
        TypeError
    ):

        return 0.0


def normalize_document_type(
    document_type: Any
) -> str:

    if document_type is None:
        return ""

    value = str(
        document_type
    ).strip().upper()

    aliases = {
        "AADHAR": "AADHAAR",
        "AADHAAR CARD": "AADHAAR",
        "FORM16": "FORM_16",
        "FORM 16": "FORM_16",
        "PAY SLIP": "PAYSLIP",
        "SALARY SLIP": "SALARY_SLIP",
        "BANK STATEMENT": "BANK_STATEMENT",
        "ACCOUNT STATEMENT": "ACCOUNT_STATEMENT",
        "IDENTITY CARD": "IDENTITY_CARD",
        "DIGITAL IDENTITY CARD": "IDENTITY_CARD"
    }

    return aliases.get(
        value,
        value
    )


def get_source_weight(
    document: Dict[str, Any]
) -> float:

    document_type = normalize_document_type(
        document.get(
            "document_type",
            ""
        )
    )

    return DOCUMENT_SOURCE_WEIGHTS.get(
        document_type,
        0.80
    )


def infer_field_period(
    field: str,
    document: Dict[str, Any]
) -> Dict[str, Any]:

    structured = (
        document.get(
            "structured_data",
            {}
        )
        or {}
    )

    if not isinstance(
        structured,
        dict
    ):
        structured = {}

    income = (
        structured.get(
            "income",
            {}
        )
        or {}
    )

    if not isinstance(
        income,
        dict
    ):
        income = {}

    tax = (
        structured.get(
            "tax",
            {}
        )
        or {}
    )

    if not isinstance(
        tax,
        dict
    ):
        tax = {}

    banking = (
        structured.get(
            "banking",
            {}
        )
        or {}
    )

    if not isinstance(
        banking,
        dict
    ):
        banking = {}

    document_type = normalize_document_type(
        document.get(
            "document_type",
            ""
        )
    )

    result = {
        "type": None,
        "label": None,
        "granularity": None
    }

    income_period = income.get(
        "income_period"
    )

    financial_year = tax.get(
        "financial_year"
    )

    if document_type in {
        "FORM_16",
        "TAX"
    }:

        if financial_year:

            result["type"] = "FINANCIAL_YEAR"
            result["label"] = str(
                financial_year
            )

    elif income_period:

        result["type"] = "DOCUMENT_PERIOD"
        result["label"] = str(
            income_period
        )

    if field in {
        "monthly_income"
    }:

        result["granularity"] = "MONTHLY"

    elif field in {
        "annual_income",
        "gross_salary",
        "taxable_income",
        "gross_total_income"
    }:

        result["granularity"] = "ANNUAL"

    elif field in {
        "gross_income",
        "net_income"
    }:

        if document_type == "PAYSLIP":

            result["granularity"] = (
                "PAYROLL_PERIOD"
            )

        elif document_type == "FORM_16":

            result["granularity"] = "ANNUAL"

    elif field == "tax_deducted":

        if document_type == "FORM_16":

            result["granularity"] = "ANNUAL"

        elif document_type == "PAYSLIP":

            result["granularity"] = (
                "PAYROLL_PERIOD"
            )

    elif field in {
        "opening_balance",
        "closing_balance",
        "average_balance",
        "total_credits",
        "total_debits"
    }:

        result["granularity"] = (
            "STATEMENT_PERIOD"
        )

    statement_start = banking.get(
        "statement_start_date"
    )

    statement_end = banking.get(
        "statement_end_date"
    )

    if statement_start or statement_end:

        result["type"] = "STATEMENT_PERIOD"
        result["start_date"] = (
            statement_start
        )
        result["end_date"] = (
            statement_end
        )

    return result


def build_evidence(
    document: Dict[str, Any],
    section: str,
    field: str,
    value: Any
) -> Dict[str, Any]:

    return {
        "file_name": document.get(
            "file_name"
        ),
        "original_file_name": document.get(
            "original_file_name"
        ),
        "document_type": document.get(
            "document_type"
        ),
        "document_category": document.get(
            "document_category"
        ),
        "section": section,
        "field": field,
        "value": value,
        "document_confidence": (
            get_document_confidence(
                document
            )
        ),
        "source_weight": (
            get_source_weight(
                document
            )
        ),
        "period": infer_field_period(
            field,
            document
        )
    }


def collect_evidence(
    documents: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:

    fields = [
        ("identity", "name"),
        ("identity", "father_name"),
        ("identity", "mother_name"),
        ("identity", "date_of_birth"),
        ("identity", "gender"),
        ("identity", "address"),
        ("identity", "pan_number"),
        ("identity", "aadhaar_number"),
        ("employment", "employer"),
        ("employment", "employee_id"),
        ("employment", "designation"),
        ("employment", "employment_type"),
        ("employment", "joining_date"),
        ("income", "income_source"),
        ("income", "monthly_income"),
        ("income", "annual_income"),
        ("income", "gross_income"),
        ("income", "net_income"),
        ("income", "tax_deducted"),
        ("income", "income_period"),
        ("banking", "bank_name"),
        ("banking", "account_holder"),
        ("banking", "account_number"),
        ("banking", "account_type"),
        ("banking", "currency"),
        ("banking", "statement_start_date"),
        ("banking", "statement_end_date"),
        ("banking", "opening_balance"),
        ("banking", "closing_balance"),
        ("banking", "total_credits"),
        ("banking", "total_debits"),
        ("banking", "average_balance"),
        ("tax", "pan_number"),
        ("tax", "assessment_year"),
        ("tax", "financial_year"),
        ("tax", "gross_total_income"),
        ("tax", "gross_salary"),
        ("tax", "taxable_income"),
        ("tax", "tax_deducted")
    ]

    evidence = []

    for document in documents:

        structured = (
            document.get(
                "structured_data",
                {}
            )
            or {}
        )

        if not isinstance(
            structured,
            dict
        ):
            continue

        for section, field in fields:

            section_data = (
                structured.get(
                    section,
                    {}
                )
                or {}
            )

            if not isinstance(
                section_data,
                dict
            ):
                continue

            value = section_data.get(
                field
            )

            if value is None or value == "":
                continue

            evidence.append(
                build_evidence(
                    document,
                    section,
                    field,
                    value
                )
            )

    return evidence


def group_evidence(
    evidence: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:

    groups = {}

    for item in evidence:

        key = (
            f"{item['section']}."
            f"{item['field']}"
        )

        groups.setdefault(
            key,
            []
        ).append(
            item
        )

    return groups


def all_values_equal(
    values: List[Any],
    normalizer
) -> bool:

    normalized = [
        normalizer(
            value
        )
        for value in values
    ]

    if not normalized:
        return False

    if any(
        value is None
        for value in normalized
    ):
        return False

    return len(
        set(normalized)
    ) == 1


def periods_differ(
    evidence: List[Dict[str, Any]]
) -> bool:

    periods = []

    for item in evidence:

        period = (
            item.get(
                "period",
                {}
            )
            or {}
        )

        period_type = period.get(
            "type"
        )

        granularity = period.get(
            "granularity"
        )

        label = period.get(
            "label"
        )

        periods.append(
            (
                period_type,
                granularity,
                label
            )
        )

    if len(
        periods
    ) < 2:

        return False

    return len(
        set(
            periods
        )
    ) > 1


def has_mixed_financial_granularity(
    evidence: List[Dict[str, Any]]
) -> bool:

    granularities = {
        (
            item.get(
                "period",
                {}
            )
            or {}
        ).get(
            "granularity"
        )
        for item in evidence
    }

    granularities.discard(
        None
    )

    return len(
        granularities
    ) > 1


def deterministic_relation(
    field_key: str,
    evidence: List[Dict[str, Any]]
) -> Optional[Dict[str, Any]]:

    if len(evidence) < 2:
        return None

    field = field_key.split(
        "."
    )[-1]

    values = [
        item["value"]
        for item in evidence
    ]

    if field == "date_of_birth":

        if all_values_equal(
            values,
            normalize_date_value
        ):

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Dates of birth match after "
                    "date normalization."
                )
            }

        return {
            "status": "UNRESOLVED_CONFLICT",
            "canonical_value": None,
            "confidence": 0.0,
            "reason": (
                "Different dates of birth were found."
            )
        }

    if field == "designation":

        if all_values_equal(
            values,
            normalize_designation
        ):

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Designation values match after "
                    "normalization."
                )
            }

        normalized = [
            normalize_designation(
                value
            )
            for value in values
        ]

        scores = []

        first_value = normalized[0]

        for current in normalized[1:]:

            scores.append(
                similarity(
                    first_value,
                    current
                )
            )

        if (
            scores
            and min(scores) >= 0.90
        ):

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": round(
                    min(scores),
                    4
                ),
                "reason": (
                    "Designation values are highly "
                    "similar after normalization."
                )
            }

        return None

    if field == "pan_number":

        normalized = [
            normalize_pan(
                value
            )
            for value in values
        ]

        if len(
            set(normalized)
        ) == 1:

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "PAN values match after normalization."
                )
            }

        return {
            "status": "UNRESOLVED_CONFLICT",
            "canonical_value": None,
            "confidence": 0.0,
            "reason": (
                "Different PAN values were found."
            )
        }

    if field == "aadhaar_number":

        normalized = [
            normalize_aadhaar(
                value
            )
            for value in values
        ]

        if len(
            set(normalized)
        ) == 1:

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Aadhaar values match after normalization."
                )
            }

        return {
            "status": "UNRESOLVED_CONFLICT",
            "canonical_value": None,
            "confidence": 0.0,
            "reason": (
                "Different Aadhaar values were found."
            )
        }

    if field == "account_number":

        normalized = [
            normalize_account(
                value
            )
            for value in values
        ]

        if len(
            set(normalized)
        ) == 1:

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Account numbers match."
                )
            }

        masked_values = [
            value
            for value in normalized
            if "X" in value or "*" in value
        ]

        full_values = [
            value
            for value in normalized
            if "X" not in value
            and "*" not in value
        ]

        for masked in masked_values:

            visible = re.sub(
                r"[^0-9]",
                "",
                masked
            )

            if not visible:
                continue

            for full in full_values:

                if full.endswith(
                    visible
                ):

                    return {
                        "status": "MASKED_MATCH",
                        "canonical_value": full,
                        "confidence": 0.98,
                        "reason": (
                            "Masked and full account numbers "
                            "share the same visible digits."
                        )
                    }

        return {
            "status": "UNRESOLVED_CONFLICT",
            "canonical_value": None,
            "confidence": 0.0,
            "reason": (
                "Bank account identifiers conflict."
            )
        }

    if field == "currency":

        normalized = [
            normalize_currency(
                value
            )
            for value in values
        ]

        if len(
            set(normalized)
        ) == 1:

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": normalized[0],
                "confidence": 1.0,
                "reason": (
                    "Currency representations are equivalent."
                )
            }

    if field == "income_source":

        normalized = [
            normalize_income_source(
                value
            )
            for value in values
        ]

        if len(
            set(normalized)
        ) == 1:

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": normalized[0],
                "confidence": 1.0,
                "reason": (
                    "Income source labels are equivalent."
                )
            }

    if field in {
        "name",
        "father_name",
        "mother_name",
        "account_holder"
    }:

        normalized = [
            normalize_name(
                value
            )
            for value in values
        ]

        if len(
            set(normalized)
        ) == 1:

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Text values match after normalization."
                )
            }

        scores = [
            similarity(
                normalized[0],
                current
            )
            for current in normalized[1:]
        ]

        if (
            scores
            and min(scores) >= 0.90
        ):

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": round(
                    min(scores),
                    4
                ),
                "reason": (
                    "Names are highly similar."
                )
            }

        return {
            "status": "UNRESOLVED_CONFLICT",
            "canonical_value": None,
            "confidence": 0.0,
            "reason": (
                "Different identity text values were found."
            )
        }

    if field == "employer":

        normalized = [
            normalize_company(
                value
            )
            for value in values
        ]

        if len(
            set(normalized)
        ) == 1:

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Employer names normalize to one entity."
                )
            }

        scores = [
            similarity(
                normalized[0],
                current
            )
            for current in normalized[1:]
        ]

        if (
            scores
            and min(scores) >= 0.82
        ):

            return {
                "status": "NORMALIZED_MATCH",
                "canonical_value": values[0],
                "confidence": round(
                    min(scores),
                    4
                ),
                "reason": (
                    "Employer names are highly similar."
                )
            }

    if field in {
        "gross_income",
        "tax_deducted",
        "net_income"
    }:

        if has_mixed_financial_granularity(
            evidence
        ) or periods_differ(
            evidence
        ):

            return {
                "status": "RELATED_DIFFERENT_PERIOD",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Values represent the same financial "
                    "concept across different valid periods "
                    "or reporting granularities."
                )
            }

        return None

    if field == "income_period":

        if periods_differ(
            evidence
        ):

            return {
                "status": "COMPARISON_NOT_APPLICABLE",
                "canonical_value": values[0],
                "confidence": 1.0,
                "reason": (
                    "Documents report valid but different "
                    "financial periods and should not be "
                    "compared as conflicting values."
                )
            }

        return None

    return None


def build_llm_payload(
    groups: Dict[str, List[Dict[str, Any]]]
) -> Dict[str, Any]:

    payload = {}

    for field_key, evidence in groups.items():

        if len(evidence) < 2:
            continue

        # Deterministic rules already handle many important fields.
        # Send only fields that still require semantic LLM judgment.
        if deterministic_relation(
            field_key,
            evidence
        ) is not None:
            continue

        payload[field_key] = {
            "evidence": [
                {
                    "value": item["value"],
                    "document_type": item[
                        "document_type"
                    ],
                    "document_category": item[
                        "document_category"
                    ],
                    "document_confidence": item[
                        "document_confidence"
                    ],
                    "source_weight": item[
                        "source_weight"
                    ],
                    "period": item["period"]
                }
                for item in evidence
            ]
        }

    return payload


def extract_json_object(
    response: Any
) -> Dict[str, Any]:

    if not isinstance(response, str):
        return {}

    cleaned = response.strip()

    # Remove Markdown fences without assuming valid JSON yet.
    cleaned = re.sub(
        r"```(?:json)?",
        "",
        cleaned,
        flags=re.IGNORECASE
    ).replace(
        "```",
        ""
    ).strip()

    # First attempt: parse the whole response.
    try:
        parsed = json.loads(cleaned)

        if isinstance(parsed, dict):
            return parsed

    except json.JSONDecodeError:
        pass

    # Second attempt: locate the first complete JSON object.
    decoder = json.JSONDecoder()

    start_positions = [
        index
        for index, char in enumerate(cleaned)
        if char == "{"
    ]

    for start in start_positions:

        try:
            parsed, _ = decoder.raw_decode(
                cleaned[start:]
            )

            if isinstance(parsed, dict):
                return parsed

        except json.JSONDecodeError:
            continue

    return {}


def call_llm_reconciliation(
    groups: Dict[str, List[Dict[str, Any]]]
) -> Dict[str, Any]:

    payload = build_llm_payload(
        groups
    )

    if not payload:
        return {}

    compact_input = json.dumps(
        payload,
        ensure_ascii=False,
        separators=(",", ":")
    )

    prompt = f"""
{RECONCILIATION_PROMPT}

Determine the relationship of each supplied evidence group.

Rules:
- Return ONLY one valid JSON object.
- No Markdown.
- No code fences.
- No comments.
- No trailing commas.
- Double quotes around every JSON key and string.
- Do not add fields that were not requested.
- Keep every reason concise.
- canonical_value must come directly from the supplied evidence.

Input:
{compact_input}

Output schema:
{{
  "fields": {{
    "section.field": {{
      "status": "NORMALIZED_MATCH",
      "canonical_value": null,
      "confidence": 0.0,
      "reason": "brief reason",
      "comparable": true
    }}
  }}
}}
"""

    try:

        response = ask_llm(
            prompt
        )

        parsed = extract_json_object(
            response
        )

        if parsed:
            return parsed

        print(
            "RECONCILIATION LLM WARNING: "
            "Primary response was not valid JSON. "
            "Retrying with a minimal prompt."
        )

        retry_prompt = f"""
Return ONLY valid JSON.

For each field below, classify the evidence as one of:
NORMALIZED_MATCH, MASKED_MATCH,
RELATED_DIFFERENT_PERIOD,
COMPARISON_NOT_APPLICABLE,
UNRESOLVED_CONFLICT.

Do not invent values.
Use the exact evidence values when possible.
No Markdown. No code fences. No trailing commas.

{compact_input}

Return:
{{
  "fields": {{
    "section.field": {{
      "status": "NORMALIZED_MATCH",
      "canonical_value": null,
      "confidence": 0.0,
      "reason": "brief reason",
      "comparable": true
    }}
  }}
}}
"""

        retry_response = ask_llm(
            retry_prompt
        )

        retry_parsed = extract_json_object(
            retry_response
        )

        if retry_parsed:
            return retry_parsed

        print(
            "RECONCILIATION LLM WARNING: "
            "Retry response was also invalid JSON. "
            "Continuing with deterministic reconciliation."
        )

        return {}

    except Exception as error:

        print(
            "RECONCILIATION LLM ERROR:",
            str(error)
        )

        # Deterministic reconciliation remains authoritative.
        return {}


def values_match(
    field: str,
    first: Any,
    second: Any
) -> tuple[bool, float]:

    if first is None or second is None:
        return False, 0.0

    if field == "date_of_birth":

        first_value = (
            normalize_date_value(
                first
            )
        )

        second_value = (
            normalize_date_value(
                second
            )
        )

        return (
            first_value == second_value,
            1.0
            if first_value == second_value
            else 0.0
        )

    if field == "designation":

        first_value = (
            normalize_designation(
                first
            )
        )

        second_value = (
            normalize_designation(
                second
            )
        )

        if first_value == second_value:

            return True, 1.0

        score = similarity(
            first_value,
            second_value
        )

        return (
            score >= 0.90,
            score
        )

    if field == "pan_number":

        first_value = normalize_pan(
            first
        )

        second_value = normalize_pan(
            second
        )

        return (
            first_value == second_value,
            1.0
            if first_value == second_value
            else 0.0
        )

    if field == "aadhaar_number":

        first_value = normalize_aadhaar(
            first
        )

        second_value = normalize_aadhaar(
            second
        )

        return (
            first_value == second_value,
            1.0
            if first_value == second_value
            else 0.0
        )

    if field == "account_number":

        first_value = normalize_account(
            first
        )

        second_value = normalize_account(
            second
        )

        if first_value == second_value:
            return True, 1.0

        first_masked = (
            "X" in first_value
            or "*" in first_value
        )

        second_masked = (
            "X" in second_value
            or "*" in second_value
        )

        if first_masked and not second_masked:

            visible = re.sub(
                r"[^0-9]",
                "",
                first_value
            )

            if (
                visible
                and second_value.endswith(
                    visible
                )
            ):
                return True, 0.98

        if second_masked and not first_masked:

            visible = re.sub(
                r"[^0-9]",
                "",
                second_value
            )

            if (
                visible
                and first_value.endswith(
                    visible
                )
            ):
                return True, 0.98

        return False, 0.0

    if field == "currency":

        first_value = normalize_currency(
            first
        )

        second_value = normalize_currency(
            second
        )

    elif field == "income_source":

        first_value = normalize_income_source(
            first
        )

        second_value = normalize_income_source(
            second
        )

    elif field == "employer":

        first_value = normalize_company(
            first
        )

        second_value = normalize_company(
            second
        )

    elif field in {
        "name",
        "father_name",
        "mother_name",
        "account_holder"
    }:

        first_value = normalize_name(
            first
        )

        second_value = normalize_name(
            second
        )

    else:

        first_value = normalize_text(
            first
        )

        second_value = normalize_text(
            second
        )

    if first_value == second_value:

        return True, 1.0

    score = similarity(
        first_value,
        second_value
    )

    if field == "employer":

        return (
            score >= 0.82,
            score
        )

    if field in {
        "name",
        "father_name",
        "mother_name",
        "account_holder"
    }:

        return (
            score >= 0.90,
            score
        )

    return (
        score >= 0.95,
        score
    )


def canonical_value_supported(
    field: str,
    canonical_value: Any,
    evidence: List[Dict[str, Any]]
) -> bool:

    if canonical_value is None:
        return False

    if field == "currency":

        normalized = normalize_currency(
            canonical_value
        )

        return any(
            normalize_currency(
                item["value"]
            ) == normalized
            for item in evidence
        )

    if field == "income_source":

        normalized = normalize_income_source(
            canonical_value
        )

        return any(
            normalize_income_source(
                item["value"]
            ) == normalized
            for item in evidence
        )

    return any(
        values_match(
            field,
            canonical_value,
            item["value"]
        )[0]
        for item in evidence
    )


def deterministic_verify(
    field_key: str,
    evidence: List[Dict[str, Any]],
    llm_result: Dict[str, Any]
) -> Dict[str, Any]:

    field = field_key.split(
        "."
    )[-1]

    deterministic = deterministic_relation(
        field_key,
        evidence
    )

    if deterministic:
        return deterministic

    if len(evidence) == 1:

        return {
            "status": "SINGLE_SOURCE",
            "canonical_value": evidence[0][
                "value"
            ],
            "confidence": evidence[0][
                "document_confidence"
            ],
            "reason": (
                "Only one source contains this field."
            )
        }

    status = (
        llm_result.get(
            "status"
        )
        if isinstance(
            llm_result,
            dict
        )
        else None
    )

    canonical_value = (
        llm_result.get(
            "canonical_value"
        )
        if isinstance(
            llm_result,
            dict
        )
        else None
    )

    comparable = (
        llm_result.get(
            "comparable",
            True
        )
        if isinstance(
            llm_result,
            dict
        )
        else True
    )

    reason = (
        llm_result.get(
            "reason",
            ""
        )
        if isinstance(
            llm_result,
            dict
        )
        else ""
    )

    try:

        confidence = float(
            llm_result.get(
                "confidence",
                0.0
            )
        )

    except (
        ValueError,
        TypeError,
        AttributeError
    ):

        confidence = 0.0

    confidence = max(
        0.0,
        min(
            1.0,
            confidence
        )
    )

    allowed_statuses = {
        "CONSISTENT",
        "NORMALIZED_MATCH",
        "MASKED_MATCH",
        "RELATED_DIFFERENT_PERIOD",
        "COMPARISON_NOT_APPLICABLE",
        "SINGLE_SOURCE",
        "UNRESOLVED_CONFLICT"
    }

    if not comparable:

        return {
            "status": "COMPARISON_NOT_APPLICABLE",
            "canonical_value": canonical_value,
            "confidence": confidence,
            "reason": (
                reason
                or
                "Evidence is not directly comparable."
            )
        }

    if status not in allowed_statuses:

        return {
            "status": "UNRESOLVED_CONFLICT",
            "canonical_value": None,
            "confidence": 0.0,
            "reason": (
                "LLM could not provide a valid reconciliation "
                "result after deterministic checks."
            )
        }

    if status in {
        "CONSISTENT",
        "NORMALIZED_MATCH",
        "MASKED_MATCH"
    }:

        if not canonical_value_supported(
            field,
            canonical_value,
            evidence
        ):

            return {
                "status": "UNRESOLVED_CONFLICT",
                "canonical_value": None,
                "confidence": 0.0,
                "reason": (
                    "LLM selected a canonical value that is "
                    "not supported by the evidence."
                )
            }

    if status == "RELATED_DIFFERENT_PERIOD":

        return {
            "status": status,
            "canonical_value": canonical_value,
            "confidence": confidence,
            "reason": (
                reason
                or
                "Values refer to different valid financial "
                "periods or reporting granularities."
            )
        }

    if status == "COMPARISON_NOT_APPLICABLE":

        return {
            "status": status,
            "canonical_value": canonical_value,
            "confidence": confidence,
            "reason": (
                reason
                or
                "Evidence is valid but not directly comparable."
            )
        }

    return {
        "status": status,
        "canonical_value": canonical_value,
        "confidence": confidence,
        "reason": reason
    }


def reconcile_field(
    field_key: str,
    evidence: List[Dict[str, Any]],
    llm_fields: Dict[str, Any]
) -> Dict[str, Any]:

    if not evidence:

        return {
            "value": None,
            "status": "NO_EVIDENCE",
            "confidence": 0.0,
            "supporting_documents": [],
            "conflicting_evidence": [],
            "evidence": []
        }

    if len(evidence) == 1:

        item = evidence[0]

        return {
            "value": item["value"],
            "status": "SINGLE_SOURCE",
            "confidence": item[
                "document_confidence"
            ],
            "supporting_documents": [
                item["file_name"]
            ],
            "conflicting_evidence": [],
            "evidence": evidence
        }

    llm_result = (
        llm_fields.get(
            field_key,
            {}
        )
        if isinstance(
            llm_fields,
            dict
        )
        else {}
    )

    verified = deterministic_verify(
        field_key,
        evidence,
        llm_result
    )

    status = verified[
        "status"
    ]

    canonical_value = verified.get(
        "canonical_value"
    )

    supporting_documents = []
    conflicting_evidence = []

    field = field_key.split(
        "."
    )[-1]

    if status in {
        "CONSISTENT",
        "NORMALIZED_MATCH",
        "MASKED_MATCH"
    }:

        for item in evidence:

            if values_match(
                field,
                canonical_value,
                item["value"]
            )[0]:

                supporting_documents.append(
                    item["file_name"]
                )

            else:

                conflicting_evidence.append(
                    item
                )

    elif status in {
        "RELATED_DIFFERENT_PERIOD",
        "COMPARISON_NOT_APPLICABLE"
    }:

        supporting_documents = [
            item["file_name"]
            for item in evidence
        ]

    elif status == "UNRESOLVED_CONFLICT":

        for item in evidence:

            if (
                canonical_value is not None
                and values_match(
                    field,
                    canonical_value,
                    item["value"]
                )[0]
            ):

                supporting_documents.append(
                    item["file_name"]
                )

            else:

                conflicting_evidence.append(
                    item
                )

    if (
        canonical_value is None
        and evidence
        and status not in {
            "UNRESOLVED_CONFLICT"
        }
    ):

        canonical_value = (
            evidence[0]["value"]
        )

    return {
        "value": canonical_value,
        "status": status,
        "confidence": round(
            float(
                verified.get(
                    "confidence",
                    0.0
                )
            ),
            4
        ),
        "reason": verified.get(
            "reason",
            ""
        ),
        "supporting_documents": (
            supporting_documents
        ),
        "conflicting_evidence": (
            conflicting_evidence
        ),
        "evidence": evidence
    }


def calculate_weighted_score(
    reconciled_data: Dict[str, Any]
) -> Dict[str, Any]:

    weighted_total = 0.0
    weight_total = 0.0

    comparable_fields = 0
    consistent_fields = 0
    review_fields = 0
    conflict_fields = 0
    single_source_fields = 0
    not_comparable_fields = 0

    for section, section_data in (
        reconciled_data.items()
    ):

        if not isinstance(
            section_data,
            dict
        ):
            continue

        for field, result in (
            section_data.items()
        ):

            if not isinstance(
                result,
                dict
            ):
                continue

            status = result.get(
                "status"
            )

            field_key = (
                f"{section}.{field}"
            )

            weight = FIELD_WEIGHTS.get(
                field_key,
                1.0
            )

            if status == "NO_EVIDENCE":
                continue

            if status == "SINGLE_SOURCE":

                single_source_fields += 1
                continue

            if status in {
                "RELATED_DIFFERENT_PERIOD",
                "COMPARISON_NOT_APPLICABLE"
            }:

                not_comparable_fields += 1
                continue

            comparable_fields += 1
            weight_total += weight

            if status in {
                "CONSISTENT",
                "NORMALIZED_MATCH",
                "MASKED_MATCH"
            }:

                weighted_total += weight
                consistent_fields += 1

            elif status == "UNRESOLVED_CONFLICT":

                conflict_fields += 1

            else:

                try:

                    confidence = float(
                        result.get(
                            "confidence",
                            0.0
                        )
                    )

                except (
                    ValueError,
                    TypeError
                ):

                    confidence = 0.0

                weighted_total += (
                    weight
                    * max(
                        0.0,
                        min(
                            1.0,
                            confidence
                        )
                    )
                )

                review_fields += 1

    if comparable_fields == 0:

        return {
            "score": None,
            "status": "NOT_ASSESSABLE",
            "weighted_fields": 0.0,
            "comparable_fields": 0,
            "consistent_fields": 0,
            "review_fields": 0,
            "conflict_fields": 0,
            "single_source_fields": (
                single_source_fields
            ),
            "not_comparable_fields": (
                not_comparable_fields
            )
        }

    score = (
        weighted_total
        / weight_total
    ) * 100

    if conflict_fields > 0 and score < 60:

        status = "INCONSISTENT"

    elif conflict_fields > 0:

        status = "REVIEW"

    elif score >= 95:

        status = "CONSISTENT"

    elif score >= 80:

        status = "MOSTLY_CONSISTENT"

    elif score >= 60:

        status = "REVIEW"

    else:

        status = "INCONSISTENT"

    return {
        "score": round(
            score,
            2
        ),
        "status": status,
        "weighted_fields": round(
            weight_total,
            2
        ),
        "comparable_fields": (
            comparable_fields
        ),
        "consistent_fields": (
            consistent_fields
        ),
        "review_fields": (
            review_fields
        ),
        "conflict_fields": (
            conflict_fields
        ),
        "single_source_fields": (
            single_source_fields
        ),
        "not_comparable_fields": (
            not_comparable_fields
        )
    }


def collect_conflicts(
    reconciled_data: Dict[str, Any]
) -> List[Dict[str, Any]]:

    conflicts = []

    for section, section_data in (
        reconciled_data.items()
    ):

        if not isinstance(
            section_data,
            dict
        ):
            continue

        for field, result in (
            section_data.items()
        ):

            if result.get(
                "status"
            ) != "UNRESOLVED_CONFLICT":

                continue

            if field in {
                "pan_number",
                "aadhaar_number",
                "account_number"
            }:

                severity = "CRITICAL"

            elif field in {
                "name",
                "date_of_birth",
                "father_name"
            }:

                severity = "HIGH"

            else:

                severity = "MEDIUM"

            conflicts.append(
                {
                    "section": section,
                    "field": field,
                    "severity": severity,
                    "canonical_value": result.get(
                        "value"
                    ),
                    "supporting_documents": (
                        result.get(
                            "supporting_documents",
                            []
                        )
                    ),
                    "conflicting_evidence": (
                        result.get(
                            "conflicting_evidence",
                            []
                        )
                    ),
                    "reason": result.get(
                        "reason",
                        ""
                    )
                }
            )

    return conflicts


def reconcile_documents(
    documents: List[Dict[str, Any]]
) -> Dict[str, Any]:

    if not documents:

        return {
            "status": "NO_EVIDENCE",
            "consistency": {
                "score": None,
                "status": "NOT_ASSESSABLE"
            },
            "reconciled_data": {},
            "conflicts": [],
            "llm_reconciliation": {
                "used": False
            }
        }

    evidence = collect_evidence(
        documents
    )

    groups = group_evidence(
        evidence
    )

    llm_response = (
        call_llm_reconciliation(
            groups
        )
    )

    llm_fields = (
        llm_response.get(
            "fields",
            {}
        )
        if isinstance(
            llm_response,
            dict
        )
        else {}
    )

    reconciled_data = {}

    for field_key, field_evidence in (
        groups.items()
    ):

        section, field = field_key.split(
            ".",
            1
        )

        reconciled_data.setdefault(
            section,
            {}
        )[field] = reconcile_field(
            field_key,
            field_evidence,
            llm_fields
        )

    consistency = calculate_weighted_score(
        reconciled_data
    )

    conflicts = collect_conflicts(
        reconciled_data
    )

    if conflicts:

        status = "REVIEW"

    else:

        status = consistency[
            "status"
        ]

    return {
        "status": status,
        "consistency": consistency,
        "reconciled_data": reconciled_data,
        "conflicts": conflicts,
        "llm_reconciliation": {
            "used": bool(
                llm_response
            )
        }
    }