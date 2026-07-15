"""
Safety layer: since SQL is being generated automatically (by an LLM or a
rule-based parser) from free-form voice input, we NEVER trust it blindly.

This module guarantees that only a single, read-only SELECT statement can
ever reach the database — anything else (INSERT/UPDATE/DELETE/DROP/ALTER/
TRUNCATE, multiple stacked statements, comments hiding a second statement,
etc.) is rejected before execution.
"""

import re

BLOCKED_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE",
    "CREATE", "REPLACE", "GRANT", "REVOKE", "EXEC", "EXECUTE",
    "CALL", "MERGE", "LOAD_FILE", "INTO OUTFILE", "INTO DUMPFILE",
]


class QueryNotAllowedError(Exception):
    pass


def is_safe_select(sql_query: str) -> bool:
    """
    Raises QueryNotAllowedError if the query is anything other than a
    single, safe, read-only SELECT statement. Returns True otherwise.
    """
    if not sql_query or not sql_query.strip():
        raise QueryNotAllowedError("Empty SQL query.")

    cleaned = sql_query.strip().rstrip(";").strip()

    # Reject multiple statements stacked together (basic defense against ; injection)
    if ";" in cleaned:
        raise QueryNotAllowedError("Multiple SQL statements are not allowed.")

    if not re.match(r"^\s*SELECT\b", cleaned, re.IGNORECASE):
        raise QueryNotAllowedError("Only SELECT queries are permitted.")

    upper_query = cleaned.upper()
    for keyword in BLOCKED_KEYWORDS:
        if re.search(rf"\b{keyword}\b", upper_query):
            raise QueryNotAllowedError(f"Query contains a disallowed keyword: {keyword}")

    return True
