def chunk_text(text, chunk_size=1000, overlap=200):

    if not text:
        return []

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk_size or overlap")

    chunks = []

    step = chunk_size - overlap

    for i in range(0, len(text), step):
        chunk = text[i:i + chunk_size]
        chunks.append(chunk)

    return chunks



def chunk_pages(pages, chunk_size=1000, overlap=200):
    all_chunks = []

    for page in pages:
        page_chunks = chunk_text(
            page["text"],
            chunk_size,
            overlap 
        )

        for chunk in page_chunks:
            all_chunks.append({
                "text": chunk,
                "page_number": page["page_number"]
            })

    return all_chunks
