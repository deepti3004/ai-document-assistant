# #TESTING THE PDF SERVICE

# from app.services.pdf_service import extract_text_from_pdf

# text = extract_text_from_pdf("system design.pdf")

# print(text)

## TESTING THE TEXT CHUNKER

# from app.utils.text_chunker import chunk_text

# text = "A" * 2500

# chunks = chunk_text(text)

# print("Total chunks:", len(chunks))

# for i, chunk in enumerate(chunks):
#     print(f"Chunk {i + 1}: {len(chunk)} characters")


## TESTING THE NUMERICAL EMBEDDINGS

# from app.services.embedding_service import generate_embeddings

# chunks = [
#     "Redis is an in-memory database used for caching.",
#     "SQL databases store structured relational data.",
#     "FAISS is used for efficient similarity search."
# ]

# embeddings = generate_embeddings(chunks)

# print("Number of embeddings:", len(embeddings))
# print("Embedding dimensions:", embeddings.shape)
# print("First embedding:", embeddings[0])


# # TESTING FAISS VECTOR STORE WITH RANDOM EMBEDDINGS

# import numpy as np
# from app.services.vector_store import VectorStore

# # Sample embeddings
# embeddings = np.random.random((3, 384)).astype("float32")

# # Create vector store
# store = VectorStore()

# # Add embeddings
# store.add_embeddings(embeddings)

# # Search using the first embedding
# distances, indices = store.search(embeddings[0], k=2)

# print("Distances:", distances)# distance between the first and third embeddings. Lower distance greater similarity
# print("Indices:", indices)

## TESTING ENTIRE PIPELINE

# from app.services.embedding_service import generate_embeddings
# from app.services.vector_store import VectorStore

# chunks = [
#     "SQL databases store structured relational data.",
#     "Redis is an in-memory database used for caching.",
#     "FAISS is used for efficient similarity search."
# ]

# # Generate embeddings
# embeddings = generate_embeddings(chunks)

# # Create FAISS vector store
# store = VectorStore(dimension=384)

# # Add embeddings
# store.add_embeddings(embeddings)

# # Search using a question
# query = "What is Redis used for?"
# query_embedding = generate_embeddings([query])[0]

# distances, indices = store.search(query_embedding, k=3)

# # Display results
# for index in indices[0]:
#     print(chunks[index])

##TESTING UPDATED VECTOR STORE WITH CHUNKS

# from app.services.embedding_service import generate_embeddings
# from app.services.vector_store import VectorStore

# chunks = [
#     "Redis is an in-memory database used for caching.",
#     "SQL databases store structured relational data.",
#     "FAISS is used for efficient similarity search."
# ]

# embeddings = generate_embeddings(chunks)

# store = VectorStore()
# store.add_embeddings(embeddings, chunks)

# query = "What is Redis used for?"
# query_embedding = generate_embeddings([query])[0]

# results = store.search(query_embedding, k=3)

# for result in results:
#     print("Chunk:", result["chunk"])
#     print("Distance:", result["distance"])
#     print()


##VERIFY GENAI SETUP

# from dotenv import load_dotenv
# from google import genai
# import os

# load_dotenv()

# api_key = os.getenv("GEMINI_API_KEY")

# client = genai.Client(api_key=api_key)

# response = client.models.generate_content(
#     model="gemini-3.5-flash-lite",
#     contents="Explain RAG in two simple sentences."
# )

# print(response.text)

##TEST LLM SERVICE INDEPENDENTLY


# from app.services.llm_service import generate_answer

# context = """
# Database sharding is a technique that splits a large dataset
# across multiple database instances.

# It helps distribute the data and workload so that a single
# database server does not have to handle everything.
# """

# query = "What is database sharding and why is it used?"

# answer = generate_answer(query, context)

# print("Question:", query)
# print("\nGenerated Answer:", answer)


##TEST PAGE-WISE EXTRACTION FROM PDF

# from app.services.pdf_service import extract_pages_from_pdf

# pages = extract_pages_from_pdf("system design.pdf")

# print("Total pages extracted:", len(pages))

# for page in pages[:3]:
#     print("\nPage:", page["page_number"])
#     print("Text preview:", page["text"][:200])


##TEST PAGE-WISE CHUNKING

# from app.services.pdf_service import extract_pages_from_pdf
# from app.utils.text_chunker import chunk_pages

# pages = extract_pages_from_pdf("system design.pdf")

# chunks = chunk_pages(pages)

# print("Total chunks:", len(chunks))

# for chunk in chunks[:5]:
#     print("\nPage:", chunk["page_number"])
#     print("Chunk preview:", chunk["text"][:150])


##TEST UPDATED VECTOR STORE


# from app.services.embedding_service import generate_embeddings
# from app.services.vector_store import VectorStore

# chunks = [
#     {
#         "text": "Redis is an in-memory database used for caching.",
#         "filename": "database.pdf",
#         "page_number": 2
#     },
#     {
#         "text": "SQL databases store structured relational data.",
#         "filename": "database.pdf",
#         "page_number": 3
#     },
#     {
#         "text": "FAISS is used for efficient similarity search.",
#         "filename": "ai.pdf",
#         "page_number": 7
#     }
# ]

# texts = [chunk["text"] for chunk in chunks]

# embeddings = generate_embeddings(texts)

# store = VectorStore()
# store.add_embeddings(embeddings, chunks)

# query = "What is Redis used for?"
# query_embedding = generate_embeddings([query])[0]

# results = store.search(query_embedding, k=3)

# for result in results:
#     print("\nChunk:", result["chunk"])
#     print("Filename:", result["filename"])
#     print("Page:", result["page_number"])
#     print("Distance:", result["distance"])


##TEST PERSISTENCE INDEPENDENTLY

# from app.services.embedding_service import generate_embeddings
# from app.services.vector_store import VectorStore

# # Create a vector store and add sample data
# chunks = [
#     {
#         "text": "Redis is an in-memory database used for caching.",
#         "filename": "database.pdf",
#         "page_number": 2
#     },
#     {
#         "text": "FAISS performs efficient similarity search.",
#         "filename": "ai.pdf",
#         "page_number": 7
#     }
# ]

# texts = [chunk["text"] for chunk in chunks]
# embeddings = generate_embeddings(texts)

# store = VectorStore()
# store.add_embeddings(embeddings, chunks)

# print("Data saved successfully!")

# # Create a NEW instance to simulate a server restart
# new_store = VectorStore()

# query = "What is Redis used for?"
# query_embedding = generate_embeddings([query])[0]

# results = new_store.search(query_embedding, k=2)

# print("\nResults after loading saved index:")

# for result in results:
#     print("\nChunk:", result["chunk"])
#     print("Filename:", result["filename"])
#     print("Page:", result["page_number"])


from app.services.vector_store import VectorStore

# print("VectorStore imported successfully")

# store = VectorStore()

# print("Vector store loaded")
# print("Before deletion:", len(store.chunks))

# document_id = input("Enter document ID to delete: ")

# deleted_count = store.delete_document(document_id)

# print("Deleted chunks:", deleted_count)
# print("After deletion:", len(store.chunks))
# print("FAISS vectors:", store.index.ntotal)

# print("\nReloading vector store...")

# new_store = VectorStore()

# print("Reloaded chunks:", len(new_store.chunks))
# print("Reloaded vectors:", new_store.index.ntotal)


##TESTING THE HASH FUNCTION
# from app.services.document_service import calculate_file_hash

# file1 = b"Hello PDF"
# file2 = b"Hello PDF"
# file3 = b"Different PDF"

# hash1 = calculate_file_hash(file1)
# hash2 = calculate_file_hash(file2)
# hash3 = calculate_file_hash(file3)

# print("Hash 1:", hash1)
# print("Hash 2:", hash2)
# print("Hash 3:", hash3)

# print("Same content:", hash1 == hash2)
# print("Different content:", hash1 != hash3)


##TEMPORARY CHECK
# from app.services.document_service import vector_store

# for chunk in vector_store.chunks:
#     if chunk.get("file_hash"):
#         print("Filename:", chunk["filename"])
#         print("Hash:", chunk["file_hash"])
#         break


##TEST DATABASE.PY
# from app.database.connection import engine

# connection = engine.connect()

# print("Database connected successfully!")

# connection.close()
