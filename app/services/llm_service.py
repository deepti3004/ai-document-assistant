
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in environment variables")

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.5-flash-lite"


def generate_answer(query, context):

    prompt = f"""
You are an AI research assistant.

Answer the user's question using ONLY the provided context.

Instructions:
1. Give a clear and accurate answer.
2. Cite supporting information using the exact source labels
   provided in the context, such as [Source 1].
3. Place citations immediately after the relevant statements.
4. Do not invent or modify source labels.
5. If the context does not contain the answer, say:
   "I could not find sufficient information in the uploaded documents."
6. Do not use external knowledge.

Context:
{context}

Question:
{query}

Answer:
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text
