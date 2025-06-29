import os
import json
import argparse
import pandas as pd
from openai import AzureOpenAI
import io 

# Load environment variables from .env (AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY, AZURE_OPENAI_DEPLOYMENT)
AZURE_OPENAI_ENDPOINT = "https://chatbotaiap.openai.azure.com/"
AZURE_OPENAI_KEY = "2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI"
AZURE_OPENAI_DEPLOYMENT = "gpt-4o"  # or your specific deployment name

if not (AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY and AZURE_OPENAI_DEPLOYMENT):
    raise RuntimeError("Ensure AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY, and AZURE_OPENAI_DEPLOYMENT are set in .env")

# Initialize Azure OpenAI client
client = AzureOpenAI(
    azure_endpoint="https://chatbotaiap.openai.azure.com/",  # Your endpoint
    api_key="2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI",
    api_version="2025-01-01-preview",
)


# def load_excel(path: str) -> dict:
#     """
#     Reads an Excel file from disk.
#     Returns a mapping of sheet names to list-of-row-dicts.
#     Fills missing values with empty strings.
#     """
#     # try:
#     #     sheets = pd.read_excel(path, sheet_name=None)
#     # except Exception as e:
#     #     print(f"Warning: could not read '{path}': {e}")
#     #     return {}

#     # data = {}
#     # for name, df in sheets.items():
#     #     # Convert to JSON-serializable records
#     #     data[name] = df.fillna("").to_dict(orient="records")
#     # return data
#     try:
#         with open(path, "rb") as f:
#             file_bytes = f.read()
#     except Exception as e:
#         print(f"Warning: could not read '{path}': {e}")
#         return {}

#     return {io.BytesIO(file_bytes)}


def load_excel_buffer(path: str) -> io.BytesIO:
    """
    Reads the file into memory and hands you back a BytesIO
    you can feed into pandas.
    """
    try:
        with open(path, "rb") as f:
            file_bytes = f.read()
    except Exception as e:
        raise RuntimeError(f"Could not read '{path}': {e}")

    return pd.read_excel(io.BytesIO(file_bytes))


def build_prompt(excel_data: dict, question: str) -> str:
    """
    Constructs the system+user prompt embedding the Excel JSON.
    """
    excel_json = json.dumps(excel_data, default=str)
    system_msg = (
    "You are a specialized AI assistant for analyzing Excel workbooks containing unstructured data on individuals "
    "who may be suspected scammers. The workbook content is provided as a JSON object, with sheet names, headers, and row values. "
    "Your task is to ingest all sheets, detect and group related records (e.g., by phone number, payment ID, or name similarities), "
    "and extract key insights—such as patterns of upfront payments, repeated identifiers, or common aliases. "
    "When the user asks questions, locate the relevant data in the JSON, perform any necessary grouping or summarization, "
    "and respond concisely. Wherever possible, format your answers as JSON with clear field names "
    "(for example: {\"group\": \"UPI IDs\", \"values\": [\"123@oksbi\", \"456@ybl\"], \"count\": 2}). "
    "If data is missing or an operation cannot be performed, return a JSON error (e.g. {\"error\": \"No matching records found\"})."
)

    user_msg = f"Workbook JSON: {excel_json}\n###\nQuestion: {question}"
    return system_msg, user_msg


def ask_question(excel_data: dict, question: str) -> str:
    system_msg, user_msg = build_prompt(excel_data, question)
    response = client.chat.completions.create(
        model=AZURE_OPENAI_DEPLOYMENT,
        messages=[
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg}
        ],
        temperature=0,
        max_tokens=2048
    )
    return response.choices[0].message.content
