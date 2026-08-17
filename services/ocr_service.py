# import easyocr

# reader = easyocr.Reader(
#     ['en'],
#     gpu=False
# )

# def extract_text(file_path):

#     result = reader.readtext(
#         file_path
#     )

#     texts = []

#     for item in result:
#         texts.append(
#             item[1]
#         )

#     return "\n".join(texts)


# from paddleocr import PPStructureV3


# pipeline = PPStructureV3(
#     lang="en",

#     use_doc_orientation_classify=True,
#     use_doc_unwarping=True,
#     use_textline_orientation=True,

#     use_table_recognition=True,
#     use_region_detection=True,

#     use_formula_recognition=False,
#     use_chart_recognition=False,
# )


# def extract_document_data(file_path: str):
#     """
#     Analyze a document using PP-StructureV3.
#     """

#     if not file_path:
#         raise ValueError("File path is required")

#     results = pipeline.predict(file_path)

#     return list(results)

from paddleocr import PPStructureV3


pipeline = PPStructureV3(
    lang="en",
    use_doc_orientation_classify=True,
    use_doc_unwarping=True,
    use_textline_orientation=True,
    use_table_recognition=True,
    use_region_detection=True,
    use_formula_recognition=False,
    use_chart_recognition=False
)


def extract_document_data(
    file_path: str
):

    if not file_path:
        raise ValueError(
            "File path is required"
        )

    results = pipeline.predict(
        file_path
    )

    return list(
        results
    )