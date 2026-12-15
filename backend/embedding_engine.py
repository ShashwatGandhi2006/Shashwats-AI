
import threading

import numpy as np
import ollama


EMBEDDING_MODEL = "nomic-embed-text"

EMBEDDING_DIMENSION = 768

BATCH_SIZE = 8

client = ollama.Client(
    host="http://127.0.0.1:11434",
    timeout=120
)

embedding_lock = threading.Lock()


def normalize_vector(vector):

    vector = np.asarray(
        vector,
        dtype=np.float32
    )

    if vector.shape != (EMBEDDING_DIMENSION,):

        raise ValueError(
            "Unexpected embedding dimensions."
        )

    if not np.all(np.isfinite(vector)):

        raise ValueError(
            "Embedding contains invalid values."
        )

    norm = np.linalg.norm(vector)

    if not np.isfinite(norm) or norm == 0:

        raise ValueError(
            "Invalid embedding vector norm."
        )

    return vector / norm


def generate_embeddings(
    texts,
    task="document"
):

    if task not in ("document", "query"):

        raise ValueError(
            "Invalid embedding task."
        )

    if not texts:
        return []

    prefix = (
        "search_document: "
        if task == "document"
        else "search_query: "
    )

    prepared_texts = []

    for text in texts:

        if not isinstance(text, str):

            raise ValueError(
                "Embedding input must be text."
            )

        if not text.strip():

            raise ValueError(
                "Cannot embed empty text."
            )

        prepared_texts.append(
            prefix + text
        )

    embeddings = []

    with embedding_lock:

        try:

            for start in range(
                0,
                len(prepared_texts),
                BATCH_SIZE
            ):

                batch = prepared_texts[
                    start:start + BATCH_SIZE
                ]

                response = client.embed(
                    model=EMBEDDING_MODEL,
                    input=batch,
                    truncate=False,
                    keep_alive="2m",
                    options={
                        "num_ctx": 2048
                    }
                )

                vectors = response.embeddings

                if len(vectors) != len(batch):

                    raise RuntimeError(
                        "Embedding count mismatch."
                    )

                for vector in vectors:

                    embeddings.append(
                        normalize_vector(vector)
                    )

        finally:

            try:

                client.embed(
                    model=EMBEDDING_MODEL,
                    input=[],
                    keep_alive=0
                )

            except Exception:
                pass

    return embeddings


def embed_document_chunks(chunks):

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    return generate_embeddings(
        texts,
        task="document"
    )


def embed_query(question):

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    if len(question) > 3000:

        raise ValueError(
            "Document search query is too long."
        )

    embeddings = generate_embeddings(
        [question],
        task="query"
    )

    return embeddings[0]


def cosine_similarity(vector_a, vector_b):

    vector_a = normalize_vector(vector_a)

    vector_b = normalize_vector(vector_b)

    return float(
        np.clip(
            np.dot(vector_a, vector_b),
            -1.0,
            1.0
        )
    )
