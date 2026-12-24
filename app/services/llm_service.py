
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in environment variables")

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.5-flash-lite"


def generate_answer(query, context, conversation_history=None):

    history = ""

    if conversation_history:
        history = "\n".join(
            f"{message['role']}: {message['content']}"
            for message in conversation_history
        )

    prompt = f"""
You are an AI research assistant.

Answer the user's question using ONLY the provided context.
Use conversation history to understand follow-up questions.

Instructions:
1. Give a clear and accurate answer.
2. Cite supporting information using the exact source labels
   provided in the context, such as [Source 1].
3. Place citations immediately after relevant statements.
4. Do not invent or modify source labels.
5. If the context contains partial information, answer using
   the available information and clearly mention what is missing.
6. Say "I could not find sufficient information in the uploaded
   documents" only when the context contains no relevant information.
7. Do not use external knowledge.
8. Use conversation history only to understand the user's intent.
   The uploaded document context remains the only source of factual answers.

Conversation History:
{history}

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


def rewrite_query(query, conversation_history):

    if not conversation_history:
        return query

    history = "\n".join(
        f"{message['role']}: {message['content']}"
        for message in conversation_history
    )

    prompt = f"""
Given the conversation history and the latest question,
rewrite the latest question as a standalone question.

Rules:
1. Resolve references like "it", "its", and "they".
2. Preserve the original meaning.
3. Do not answer the question.
4. Return only the rewritten question.

Conversation History:
{history}

Latest Question:
{query}

Standalone Question:
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text.strip()