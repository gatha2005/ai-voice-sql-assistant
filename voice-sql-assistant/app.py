"""
AI Voice-Based SQL Database Assistant
--------------------------------------
Flask backend that:
  1. Accepts natural-language text (converted from speech in the browser)
  2. Converts it into a safe, read-only SQL query (Gemini API if configured,
     otherwise a free offline rule-based parser)
  3. Executes the query against MySQL
  4. Returns the results (and an SQL-error-safe response) as JSON

Run:
    python app.py
"""

import os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

from db_config import get_connection, get_schema_context
from nl_to_sql import natural_language_to_sql, SQLGenerationError
from query_guard import is_safe_select, QueryNotAllowedError

load_dotenv()

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/schema", methods=["GET"])
def schema():
    """Return the current database schema (used to show the user what they can ask)."""
    try:
        schema_text = get_schema_context()
        return jsonify({"success": True, "schema": schema_text})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/process", methods=["POST"])
def process():
    """
    Main endpoint. Expects JSON: { "text": "show all employees earning more than 50000" }
    Returns JSON:  { success, sql, columns, rows, spoken_answer, error }
    """
    data = request.get_json(silent=True) or {}
    user_text = (data.get("text") or "").strip()

    if not user_text:
        return jsonify({"success": False, "error": "No speech/text received."}), 400

    # Step 1: NL -> SQL
    try:
        schema_context = get_schema_context()
        sql_query = natural_language_to_sql(user_text, schema_context)
    except SQLGenerationError as e:
        return jsonify({"success": False, "error": f"Could not understand the request: {e}"}), 200

    # Step 2: Safety check — only allow read-only SELECT statements
    try:
        is_safe_select(sql_query)
    except QueryNotAllowedError as e:
        return jsonify({
            "success": False,
            "sql": sql_query,
            "error": f"Blocked for safety: {e}"
        }), 200

    # Step 3: Execute
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(sql_query)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        return jsonify({
            "success": False,
            "sql": sql_query,
            "error": f"Database error: {e}"
        }), 200

    # Step 4: Build a short spoken-friendly summary
    spoken_answer = build_spoken_summary(user_text, columns, rows)

    return jsonify({
        "success": True,
        "sql": sql_query,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "spoken_answer": spoken_answer
    })


def build_spoken_summary(user_text, columns, rows):
    """Create a short natural-language sentence describing the result, for TTS playback."""
    if not rows:
        return "No matching records were found."

    if len(rows) == 1 and len(columns) == 1:
        return f"The answer is {rows[0][0]}."

    if len(rows) == 1:
        pairs = ", ".join(f"{col} is {val}" for col, val in zip(columns, rows[0]))
        return f"Found one record where {pairs}."

    return f"Found {len(rows)} matching records. Showing results in the table below."


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "True") == "True"
    app.run(host="0.0.0.0", port=port, debug=debug)
