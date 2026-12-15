
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from embedding_engine import (
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSION,
    normalize_vector
)


DATA_DIR = Path(__file__).resolve().parent.parent / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "vector_store.db"

MAX_TOTAL_CHUNKS = 20000


def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


@contextmanager
def connect():

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    try:

        yield connection

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def init_vector_store():

    with connect() as connection:

        connection.execute(
            "PRAGMA journal_mode = WAL"
        )

        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                stored_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                chunk_count INTEGER NOT NULL,
                embedding_model TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                page INTEGER,
                text TEXT NOT NULL,
                embedding BLOB NOT NULL,

                FOREIGN KEY (document_id)
                REFERENCES documents(id)
                ON DELETE CASCADE,

                UNIQUE(document_id, chunk_index)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_chunks_document
            ON chunks(document_id)
        """)


def save_document(document, embeddings):

    chunks = document["chunks"]

    if len(chunks) != len(embeddings):

        raise ValueError(
            "Chunk and embedding counts do not match."
        )

    if not chunks:

        raise ValueError(
            "Cannot save an empty document."
        )

    rows = []

    for chunk, embedding in zip(
        chunks,
        embeddings
    ):

        vector = normalize_vector(embedding)

        rows.append((
            document["id"],
            chunk["chunk_index"],
            chunk["page"],
            chunk["text"],
            sqlite3.Binary(
                vector.astype("<f4").tobytes()
            )
        ))

    with connect() as connection:

        connection.execute(
            "BEGIN IMMEDIATE"
        )

        total = connection.execute(
            "SELECT COUNT(*) FROM chunks"
        ).fetchone()[0]

        if total + len(chunks) > MAX_TOTAL_CHUNKS:

            raise ValueError(
                "Local document database is full. "
                "Delete unused documents first."
            )

        connection.execute("""
            INSERT INTO documents (
                id,
                filename,
                stored_name,
                file_type,
                file_size,
                chunk_count,
                embedding_model,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            document["id"],
            document["filename"],
            document["stored_name"],
            document["file_type"],
            document["file_size"],
            len(chunks),
            EMBEDDING_MODEL,
            current_time()
        ))

        connection.executemany("""
            INSERT INTO chunks (
                document_id,
                chunk_index,
                page,
                text,
                embedding
            )
            VALUES (?, ?, ?, ?, ?)
        """, rows)

    return get_document(
        document["id"]
    )


def get_document(document_id):

    with connect() as connection:

        row = connection.execute("""
            SELECT *
            FROM documents
            WHERE id = ?
        """, (document_id,)).fetchone()

        return dict(row) if row else None


def list_documents():

    with connect() as connection:

        rows = connection.execute("""
            SELECT *
            FROM documents
            ORDER BY created_at DESC
        """).fetchall()

        return [
            dict(row)
            for row in rows
        ]


def delete_document(document_id):

    with connect() as connection:

        cursor = connection.execute("""
            DELETE FROM documents
            WHERE id = ?
        """, (document_id,))

        return cursor.rowcount > 0


def document_count():

    with connect() as connection:

        return connection.execute("""
            SELECT COUNT(*)
            FROM documents
        """).fetchone()[0]


def search_vectors(
    query_embedding,
    top_k=3,
    min_score=0.35,
    document_ids=None
):

    query = normalize_vector(
        query_embedding
    )

    top_k = max(
        1,
        min(int(top_k), 10)
    )

    if document_ids is not None:

        document_ids = list(
            dict.fromkeys(document_ids)
        )

        if not document_ids:
            return []

        if len(document_ids) > 100:

            raise ValueError(
                "Too many selected documents."
            )

    sql = """
        SELECT
            chunks.id,
            chunks.document_id,
            chunks.chunk_index,
            chunks.page,
            chunks.text,
            chunks.embedding,
            documents.filename

        FROM chunks

        JOIN documents
        ON documents.id = chunks.document_id

        WHERE documents.embedding_model = ?
    """

    parameters = [EMBEDDING_MODEL]

    if document_ids is not None:

        placeholders = ",".join(
            "?" for _ in document_ids
        )

        sql += (
            " AND chunks.document_id IN ("
            + placeholders
            + ")"
        )

        parameters.extend(document_ids)

    results = []

    with connect() as connection:

        cursor = connection.execute(
            sql,
            parameters
        )

        while True:

            rows = cursor.fetchmany(256)

            if not rows:
                break

            valid_rows = []
            vectors = []

            for row in rows:

                blob = row["embedding"]

                if len(blob) != EMBEDDING_DIMENSION * 4:
                    continue

                vector = np.frombuffer(
                    blob,
                    dtype="<f4"
                )

                if not np.all(np.isfinite(vector)):
                    continue

                valid_rows.append(row)
                vectors.append(vector)

            if not vectors:
                continue

            matrix = np.stack(vectors)

            scores = np.clip(
                matrix @ query,
                -1.0,
                1.0
            )

            for row, score in zip(
                valid_rows,
                scores
            ):

                score = float(score)

                if score < min_score:
                    continue

                results.append({
                    "document_id": row["document_id"],
                    "filename": row["filename"],
                    "chunk_index": row["chunk_index"],
                    "page": row["page"],
                    "text": row["text"],
                    "score": round(score, 4)
                })

            results.sort(
                key=lambda item: item["score"],
                reverse=True
            )

            results = results[:top_k]

    return results


def get_store_statistics():

    with connect() as connection:

        documents = connection.execute("""
            SELECT COUNT(*)
            FROM documents
        """).fetchone()[0]

        chunks = connection.execute("""
            SELECT COUNT(*)
            FROM chunks
        """).fetchone()[0]

        total_size = connection.execute("""
            SELECT COALESCE(SUM(file_size), 0)
            FROM documents
        """).fetchone()[0]

    return {
        "documents": documents,
        "chunks": chunks,
        "total_file_size": total_size,
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dimension": EMBEDDING_DIMENSION
    }


init_vector_store()
