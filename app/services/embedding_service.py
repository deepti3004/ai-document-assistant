import time
import os
import numpy as np
from google import genai
from google.genai import types
from dotenv import load_dotenv


load_dotenv()
# Initialize Gemini client
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Gemini embedding model
MODEL_NAME = "gemini-embedding-001"

# Embedding dimension
EMBEDDING_DIMENSION = 768

def generate_embeddings(chunks, task_type="RETRIEVAL_DOCUMENT"):
    if not chunks:
        return []

    all_embeddings = []

    for i in range(0, len(chunks), 32):
        batch = chunks[i:i + 32]

        for attempt in range(5):
            try:
                response = client.models.embed_content(
                    model=MODEL_NAME,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type=task_type,
                        output_dimensionality=EMBEDDING_DIMENSION
                    )
                )

                for embedding in response.embeddings:
                    all_embeddings.append(embedding.values)
  
                break

            except Exception as error:
                if "429" not in str(error) or attempt == 4:
                    raise

                wait_time = 90
                print(f"Rate limit reached. Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                
        time.sleep(2)

    return np.asarray(all_embeddings, dtype=np.float32)