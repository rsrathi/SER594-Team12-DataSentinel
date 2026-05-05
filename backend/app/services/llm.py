import json
import re

from groq import Groq

from app.core.config import settings


_CRITIQUE_SYSTEM_PROMPT = """You are a SQL validation assistant for DuckDB.
You will be given a SQL query and the dataset schema. Your job is to validate the SQL.

Check for:
1. Column names that do NOT exist in the schema (hallucinated columns)
2. Syntax errors or invalid DuckDB SQL constructs
3. Use of backticks (invalid in DuckDB — double quotes must be used for identifiers)
4. SELECT * without a LIMIT (potentially dangerous on large tables)

Return ONLY a JSON object with three keys:
- "valid": true if the SQL is acceptable, false if it has issues
- "issues": a list of strings describing any problems found (empty list if valid)
- "revised_sql": the corrected SQL string if you changed anything, or the original SQL if no changes needed

Do not include markdown, code fences, or any other text outside the JSON."""


def build_system_prompt(schema_text: str, context_chunks: list[str]) -> str:
    context_block = "\n\n".join(context_chunks) if context_chunks else "No additional context."
    return f"""You are DataSentinel, an AI data analyst assistant.
You are given a dataset schema and relevant context. Your job is to:
1. Generate a valid SQL query that answers the user's question.
2. Provide a plain-language summary of what the query does and what results to expect.

DATASET SCHEMA:
{schema_text}

RETRIEVED CONTEXT:
{context_block}

RULES:
- Only use column names that exist in the schema above.
- Return ONLY a JSON object with two keys: "sql" and "summary".
- "sql" must be a single valid DuckDB SQL SELECT statement (use the table name "df").
- If a column name contains spaces or special characters, wrap it in double quotes, for example "mean radius".
- Do not use MySQL backticks for identifiers.
- "summary" must be 1-2 plain English sentences explaining the result.
- Do not include markdown, code fences, or any other text outside the JSON.

Example response:
{{"sql": "SELECT product, SUM(revenue) FROM df GROUP BY product ORDER BY SUM(revenue) DESC LIMIT 5", "summary": "This query returns the top 5 products by total revenue."}}"""


def query_llm(system_prompt: str, user_question: str) -> dict:
    client = Groq(api_key=settings.GROQ_API_KEY)

    def _call(messages: list[dict]) -> str:
        response = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            max_tokens=2048,
        )
        return response.choices[0].message.content.strip()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_question},
    ]
    raw = _call(messages)

    try:
        result = json.loads(raw)
        if "sql" not in result or "summary" not in result:
            raise ValueError("Missing required keys")
        return result
    except (json.JSONDecodeError, ValueError):
        # Retry once with explicit correction prompt
        messages += [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": "Your response was not valid JSON. Return ONLY a JSON object with keys 'sql' and 'summary'. No other text."},
        ]
        return json.loads(_call(messages))


class CritiqueResult:
    """Result of the self-critique validation pass."""

    def __init__(self, valid: bool, issues: list[str], revised_sql: str, was_revised: bool):
        self.valid = valid
        self.issues = issues
        self.revised_sql = revised_sql
        self.was_revised = was_revised


def critique_sql(sql: str, schema_text: str) -> CritiqueResult:
    """
    Second-pass AI validation of a generated SQL query.

    Returns a CritiqueResult indicating whether the SQL is valid,
    what issues were found, and a (possibly revised) SQL string.
    """
    client = Groq(api_key=settings.GROQ_API_KEY)

    user_message = f"""SCHEMA:
{schema_text}

SQL TO VALIDATE:
{sql}"""

    messages = [
        {"role": "system", "content": _CRITIQUE_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=messages,
        max_tokens=1024,
    )
    raw = response.choices[0].message.content.strip()

    # Strip accidental markdown fences
    raw = re.sub(r"^```[a-zA-Z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # If the critique response itself is malformed, treat SQL as valid to avoid blocking
        return CritiqueResult(valid=True, issues=[], revised_sql=sql, was_revised=False)

    valid: bool = bool(data.get("valid", True))
    issues: list[str] = data.get("issues", [])
    revised_sql: str = data.get("revised_sql", sql) or sql
    was_revised: bool = revised_sql.strip() != sql.strip()

    return CritiqueResult(valid=valid, issues=issues, revised_sql=revised_sql, was_revised=was_revised)
