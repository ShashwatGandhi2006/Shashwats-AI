
import json

MAX_SQL_SIZE = 4000

SQL_RUNNER = r'''
import sqlite3
import json
import sys
import time

payload = json.loads(sys.stdin.read())

query = payload["query"]
setup = payload.get("setup", "")

connection = sqlite3.connect(":memory:")

connection.enable_load_extension(False)

connection.setlimit(
    sqlite3.SQLITE_LIMIT_LENGTH,
    100000
)

connection.setlimit(
    sqlite3.SQLITE_LIMIT_SQL_LENGTH,
    10000
)

connection.setlimit(
    sqlite3.SQLITE_LIMIT_COLUMN,
    50
)

connection.setlimit(
    sqlite3.SQLITE_LIMIT_ATTACHED,
    0
)

denied = {
    sqlite3.SQLITE_ATTACH,
    sqlite3.SQLITE_DETACH,
    sqlite3.SQLITE_PRAGMA,
    sqlite3.SQLITE_CREATE_VTABLE,
    sqlite3.SQLITE_DROP_VTABLE
}

def authorize(action, arg1, arg2, database, source):

    if action in denied:
        return sqlite3.SQLITE_DENY

    if action == sqlite3.SQLITE_FUNCTION:

        function = (arg2 or "").lower()

        if function in {
            "load_extension",
            "readfile",
            "writefile",
            "fts3_tokenizer"
        }:
            return sqlite3.SQLITE_DENY

    return sqlite3.SQLITE_OK

connection.set_authorizer(authorize)

deadline = time.monotonic() + 3

def progress():

    return int(
        time.monotonic() > deadline
    )

connection.set_progress_handler(
    progress,
    1000
)

def split_statements(script):

    statements = []
    buffer = ""

    for character in script:

        buffer += character

        if character == ";" and sqlite3.complete_statement(buffer):

            if buffer.strip():
                statements.append(buffer.strip())

            buffer = ""

    if buffer.strip():
        statements.append(buffer.strip())

    if len(statements) > 30:
        raise ValueError("Too many SQL statements.")

    return statements

def clean_value(value):

    if isinstance(value, bytes):
        return value[:100].hex()

    if isinstance(value, str):
        return value[:200]

    return value

def execute_statements(script, collect=True):

    results = []

    for statement in split_statements(script):

        cursor = connection.execute(statement)

        if cursor.description:

            columns = [
                column[0][:100]
                for column in cursor.description
            ]

            rows = cursor.fetchmany(101)

            truncated = len(rows) > 100

            if collect:

                results.append({
                    "type": "query",
                    "columns": columns,
                    "rows": [
                        [
                            clean_value(value)
                            for value in row
                        ]
                        for row in rows[:100]
                    ],
                    "row_count": min(len(rows), 100),
                    "truncated": truncated
                })

        elif collect:

            results.append({
                "type": "statement",
                "affected_rows": cursor.rowcount,
                "message": "Statement executed successfully."
            })

        cursor.close()

        if len(json.dumps(results)) > 10000:
            raise ValueError("SQL result exceeds output limit.")

    return results

try:

    if setup.strip():
        execute_statements(setup, False)

    results = execute_statements(query)

    connection.commit()

    print(json.dumps({
        "status": "success",
        "results": results
    }))

except Exception as error:

    print(json.dumps({
        "status": "sql_error",
        "error": str(error)
    }))

finally:

    connection.close()
'''


def execute_sql(query, setup_sql=""):

    from execution_engine import (
        execute_python,
        failure
    )

    if not isinstance(query, str):

        return failure(
            "rejected",
            "SQL query must be a string.",
            "sql"
        )

    if not isinstance(setup_sql, str):

        return failure(
            "rejected",
            "Setup SQL must be a string.",
            "sql"
        )

    if not query.strip():

        return failure(
            "rejected",
            "SQL query is empty.",
            "sql"
        )

    payload = json.dumps({
        "query": query,
        "setup": setup_sql
    })

    if len(payload.encode("utf-8")) > MAX_SQL_SIZE:

        return failure(
            "rejected",
            "SQL input exceeds the supported size.",
            "sql"
        )

    execution = execute_python(
        SQL_RUNNER,
        payload
    )

    execution["language"] = "sql"

    if execution["status"] != "success":
        return execution

    try:

        result = json.loads(
            execution["stdout"]
        )

    except Exception:

        return failure(
            "sandbox_error",
            "Invalid SQL execution response.",
            "sql"
        )

    if result.get("status") != "success":

        execution["status"] = "sql_error"

        execution["stderr"] = result.get(
            "error",
            "Unknown SQL error."
        )

        execution["stdout"] = ""

        return execution

    execution["results"] = result["results"]

    execution["stdout"] = json.dumps(
        result["results"],
        ensure_ascii=False
    )

    return execution


def safe_cell(value):

    if value is None:
        return "NULL"

    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "&#124;")
        .replace("`", "&#96;")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def format_sql_result(execution):

    if execution["status"] != "success":

        return (
            "**SQL execution failed:** "
            + safe_cell(
                execution.get("stderr", "")
            )
        )

    lines = ["### SQL Execution Results"]

    for index, result in enumerate(
        execution.get("results", []),
        start=1
    ):

        lines.append(
            f"\n**Statement {index}**\n"
        )

        if result["type"] == "query":

            columns = result["columns"]
            rows = result["rows"]

            lines.append(
                "| " + " | ".join(
                    safe_cell(column)
                    for column in columns
                ) + " |"
            )

            lines.append(
                "| " + " | ".join(
                    "---" for _ in columns
                ) + " |"
            )

            for row in rows:

                lines.append(
                    "| " + " | ".join(
                        safe_cell(value)
                        for value in row
                    ) + " |"
                )

            lines.append(
                f"\nRows returned: {len(rows)}"
            )

            if result.get("truncated"):

                lines.append(
                    "Additional rows were truncated."
                )

        else:

            lines.append(
                result["message"]
            )

    return "\n".join(lines)
