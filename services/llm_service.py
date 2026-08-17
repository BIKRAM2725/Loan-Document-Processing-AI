# import os
# import requests
# from dotenv import load_dotenv

# load_dotenv()

# API_URL = "https://openrouter.ai/api/v1/chat/completions"
# API_KEY = os.getenv("OPENROUTER_API_KEY")


# def ask_llm(prompt):

#     if not API_KEY:
#         raise Exception(
#             "OPENROUTER_API_KEY not found in .env"
#         )

#     headers = {
#         "Authorization": f"Bearer {API_KEY}",
#         "Content-Type": "application/json",
#         "HTTP-Referer": "http://localhost:8000",
#         "X-Title": "Loan Document Processing AI"
#     }

#     payload = {
#         # Change model if needed
#         "model": "meta-llama/llama-3.2-3b-instruct",

#         "messages": [
#             {
#                 "role": "user",
#                 "content": prompt
#             }
#         ],

#         "temperature": 0.1,
#         "max_tokens": 1000
#     }

#     try:

#         response = requests.post(
#             API_URL,
#             headers=headers,
#             json=payload,
#             timeout=60
#         )

#         data = response.json()

#         print("STATUS:", response.status_code)
#         print("RESPONSE:", data)

#         if response.status_code != 200:

#             error_message = (
#                 data.get("error", {})
#                 .get("message", "Unknown OpenRouter Error")
#             )

#             raise Exception(error_message)

#         return data["choices"][0]["message"]["content"]

#     except requests.exceptions.Timeout:
#         raise Exception("LLM request timeout")

#     except requests.exceptions.ConnectionError:
#         raise Exception("Unable to connect to OpenRouter")

#     except Exception as e:
#         raise Exception(f"LLM Error: {str(e)}")




import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL_NAME = "google/gemini-2.5-flash"


def ask_llm(prompt):

    if not API_KEY:
        raise Exception(
            "OPENROUTER_API_KEY not found in .env"
        )

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "Loan Document Processing AI"
    }

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }

        ],
        "temperature": 0.1,
        "max_tokens": 700
    }

    try:

        response = requests.post(
            API_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        data = response.json()

        print("STATUS:", response.status_code)

        if response.status_code != 200:

            error_message = (
                data.get("error", {})
                .get("message", "Unknown OpenRouter Error")
            )

            raise Exception(error_message)

        content = (
            data["choices"][0]
            ["message"]
            ["content"]
        )

        return content

    except requests.exceptions.Timeout:
        raise Exception(
            "LLM Request Timeout"
        )
    
    except requests.exceptions.ConnectionError:
        raise Exception(
            "Unable To Connect OpenRouter"
        )

    except Exception as e:
        raise Exception(
            f"LLM Error: {str(e)}"
        )