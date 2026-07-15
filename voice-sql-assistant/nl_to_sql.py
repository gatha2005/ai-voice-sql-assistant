"""
Converts natural-language questions into SQL SELECT statements.

Two modes, chosen automatically:

  1. GEMINI MODE (recommended, still free)
     If a GEMINI_API_KEY is set in .env, questions are sent to Google's
     Gemini API (free tier: https://aistudio.google.com/apikey) along with
     the live database schema, and the model returns a SQL query.

  2. OFFLINE RULE-BASED MODE (zero setup, zero API key, zero internet)
     If no API key is configured (or the Gemini call fails for any reason),
     a lightweight regex/keyword parser handles common query patterns:
        - "show/list all employees"
        - "show all employees earning more than 50000"
        - "employees in the IT department"
        - "average/total/max/min salary"
        - "count of employees"
        - "employees sorted by salary"
     This keeps the project 100% free and runnable without any external
     service — ideal for a student / portfolio project.
"""

import os
import re
import json

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
DEFAULT_TABLE = os.environ.get("DEFAULT_TABLE", "employees")


class SQLGenerationError(Exception):
    pass


def natural_language_to_sql(user_text: str, schema_context: str) -> str:
    """Main entry point used by app.py"""
    if GEMINI_API_KEY:
        try:
            return _convert_with_gemini(user_text, schema_context)
        except Exception:
            # Fall back silently to the offline parser if Gemini fails
            # (e.g. no internet, quota exceeded, bad response format)
            pass

    return _convert_with_rules(user_text, schema_context)


# ---------------------------------------------------------------------------
# MODE 1: Gemini API (free tier)
# ---------------------------------------------------------------------------

def _convert_with_gemini(user_text: str, schema_context: str) -> str:
    import requests

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    )

    prompt = f"""You are a MySQL expert. Convert the user's question into a single, valid, read-only SQL SELECT query.

Database schema:
{schema_context}

Rules:
- Output ONLY the raw SQL query, nothing else. No markdown, no explanation, no code fences.
- Only generate SELECT statements. Never generate INSERT, UPDATE, DELETE, DROP, or ALTER.
- Use only the table and column names given in the schema above.
- If the question is ambiguous, make the most reasonable assumption.

User's question: "{user_text}"

SQL query:"""

    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    response = requests.post(url, json=payload, timeout=15)
    response.raise_for_status()
    data = response.json()

    text = data["candidates"][0]["content"]["parts"][0]["text"]
    sql = _strip_code_fences(text).strip()

    if not sql:
        raise SQLGenerationError("Gemini returned an empty response.")

    return sql


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(sql)?", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"```$", "", text).strip()
    return text


# ---------------------------------------------------------------------------
# MODE 2: Offline rule-based parser (no API key / no internet required)
# ---------------------------------------------------------------------------

_NUMBER_WORDS = {
    "thousand": 1_000, "lakh": 100_000, "lac": 100_000, "crore": 10_000_000,
}


def _normalize_number(text: str) -> str:
    """Turns things like '50k', '1 lakh', '2,50,000' into a plain integer string."""
    text = text.replace(",", "").strip().lower()
    match = re.match(r"^(\d+(?:\.\d+)?)\s*(k|thousand|lakh|lac|crore)?$", text)
    if not match:
        return text
    number, unit = match.groups()
    number = float(number)
    if unit == "k":
        number *= 1_000
    elif unit in _NUMBER_WORDS:
        number *= _NUMBER_WORDS[unit]
    return str(int(number))


def _convert_with_rules(user_text: str, schema_context: str) -> str:
    text = user_text.lower().strip()
    table = _guess_table(text, schema_context)

    # --- Aggregate queries: average / total / count / max / min ---
    agg_match = re.search(
        r"\b(average|avg|total|sum|count|maximum|max|minimum|min)\b.*?\b(salary|salaries|age|price|amount|marks|score)\b",
        text,
    )
    if agg_match:
        agg_word, column_word = agg_match.groups()
        agg_map = {
            "average": "AVG", "avg": "AVG",
            "total": "SUM", "sum": "SUM",
            "count": "COUNT",
            "maximum": "MAX", "max": "MAX",
            "minimum": "MIN", "min": "MIN",
        }
        column = _singularize_column(column_word)
        func = agg_map[agg_word]
        col_expr = "*" if func == "COUNT" else column
        where_clause = _extract_where_clause(text)
        sql = f"SELECT {func}({col_expr}) AS {func.lower()}_{column} FROM {table}"
        if where_clause:
            sql += f" WHERE {where_clause}"
        return sql

    # --- "count of X" / "how many X" ---
    if re.search(r"\bhow many\b", text) or re.search(r"\bcount of\b", text):
        where_clause = _extract_where_clause(text)
        sql = f"SELECT COUNT(*) AS total_count FROM {table}"
        if where_clause:
            sql += f" WHERE {where_clause}"
        return sql

    # --- Default: show/list/get/find records, with optional WHERE + ORDER BY ---
    where_clause = _extract_where_clause(text)
    order_clause = _extract_order_clause(text)

    sql = f"SELECT * FROM {table}"
    if where_clause:
        sql += f" WHERE {where_clause}"
    if order_clause:
        sql += f" {order_clause}"

    limit_match = re.search(r"\btop\s+(\d+)\b", text)
    if limit_match:
        sql += f" LIMIT {limit_match.group(1)}"

    return sql


def _guess_table(text: str, schema_context: str) -> str:
    """Pick the table name mentioned in schema_context that best matches the question."""
    tables = re.findall(r"Table:\s*(\w+)", schema_context)
    if not tables:
        return DEFAULT_TABLE

    for table in tables:
        singular = table.rstrip("s")
        if table.lower() in text or singular.lower() in text:
            return table

    return tables[0]


def _singularize_column(word: str) -> str:
    mapping = {
        "salaries": "salary", "marks": "marks", "salary": "salary",
        "age": "age", "price": "price", "amount": "amount", "score": "score",
    }
    return mapping.get(word, word)


_COMPARATORS = [
    (r"more than|greater than|above|over|>=?", ">"),
    (r"less than|below|under|<=?", "<"),
    (r"equal to|equals|exactly|=", "="),
    (r"at least", ">="),
    (r"at most", "<="),
]


def _extract_where_clause(text: str) -> str:
    """
    Extracts simple comparison conditions like:
      "earning more than 50000"         -> salary > 50000
      "in the IT department"            -> department = 'IT'
      "older than 30"                   -> age > 30
      "with salary between 30000 and 60000" -> salary BETWEEN 30000 AND 60000
    """
    conditions = []

    # BETWEEN pattern
    between_match = re.search(
        r"between\s+([\d,k.]+)\s+and\s+([\d,k.]+)", text
    )
    if between_match:
        low, high = between_match.groups()
        conditions.append(
            f"salary BETWEEN {_normalize_number(low)} AND {_normalize_number(high)}"
        )

    # Normalize common age phrasings to a plain "age" keyword so the
    # generic comparator pattern below can pick them up.
    text = re.sub(r"\bolder than\b", "age more than", text)
    text = re.sub(r"\byounger than\b", "age less than", text)

    # Salary / numeric comparisons
    for pattern, operator in _COMPARATORS:
        match = re.search(
            rf"(?:salary|salaries|earning|earns|age|price|amount|marks|score)\D{{0,15}}(?:{pattern})\D{{0,5}}([\d,k.]+)",
            text,
        )
        if match and not between_match:
            value = _normalize_number(match.group(1))
            column = "salary"
            if "age" in text:
                column = "age"
            elif "price" in text:
                column = "price"
            elif "marks" in text:
                column = "marks"
            conditions.append(f"{column} {operator} {value}")
            break

    # Department / category filter: "in <the> IT department", "from HR", "department is Sales"
    dept_match = re.search(
        r"(?:in|from)\s+(?:the\s+)?([a-zA-Z]+)\s+department", text
    ) or re.search(r"department\s+(?:is|=)\s+([a-zA-Z]+)", text)
    if dept_match:
        dept = dept_match.group(1).strip().upper()
        conditions.append(f"department = '{dept}'")

    # Name filter: "named John", "called John"
    name_match = re.search(r"(?:named|called)\s+([a-zA-Z]+)", text)
    if name_match:
        conditions.append(f"name = '{name_match.group(1).capitalize()}'")

    return " AND ".join(conditions)


def _extract_order_clause(text: str) -> str:
    if "highest" in text or "descending" in text or "top" in text:
        col = "salary" if "salary" in text or "earning" in text else "id"
        return f"ORDER BY {col} DESC"
    if "lowest" in text or "ascending" in text:
        col = "salary" if "salary" in text or "earning" in text else "id"
        return f"ORDER BY {col} ASC"
    if "sorted by salary" in text or "order by salary" in text:
        return "ORDER BY salary DESC"
    return ""
