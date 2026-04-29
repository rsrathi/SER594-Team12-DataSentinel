import json
import logging
import os
import re

from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def _schema_to_text(schema: dict) -> str:
    lines = [f"Rows: {schema.get('row_count', 'unknown')}"]
    lines.append("Columns:")
    for col in schema.get("columns", []):
        samples = ", ".join(col.get("sample_values") or [])
        nullable_flag = "nullable" if col.get("nullable") == "true" else "not null"
        lines.append(
            f"  - {col['name']} ({col['inferred_type']}, {nullable_flag})"
            + (f"; samples: {samples}" if samples else "")
        )
    return "\n".join(lines)


def build_system_prompt(schema_text: str) -> str:
    return f"""You are DataSentinel, an AI data analyst assistant.
You are given a dataset schema. Your job is to:
1. Generate a valid SQL query that answers the user's question.
2. Provide a plain-language summary of what the query does and what results to expect.

DATASET SCHEMA:
{schema_text}

RULES:
- Only use column names that exist in the schema above.
- Return ONLY a JSON object with two keys: \"sql\" and \"summary\".
- \"sql\" must be a single valid SQL SELECT statement that uses the table name \"df\".
- \"summary\" must be 1-2 plain English sentences explaining the result.
- Do not include markdown, code fences, or any other text outside the JSON.

Example response:
{{\"sql\": \"SELECT product, SUM(revenue) FROM df GROUP BY product ORDER BY SUM(revenue) DESC LIMIT 5\", \"summary\": \"This query returns the top 5 products by total revenue.\"}}"""


def _strip_code_fences(content: str) -> str:
    content = content.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", content, flags=re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return content


def _parse_json(content: str) -> dict:
    parsed = json.loads(_strip_code_fences(content))
    if not isinstance(parsed, dict):
        raise ValueError("LLM response must be a JSON object")
    return parsed


def _get_client() -> OpenAI:
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is required for query generation.")
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def _critique_sql(client: OpenAI, schema_text: str, question: str, sql: str) -> dict:
    critique_prompt = (
        'Given this schema and SQL, will it correctly answer the question? Return '
        '{"valid": true} or {"valid": false, "corrected_sql": "...", "reason": "..."}'
    )
    response = client.chat.completions.create(
        model=DEFAULT_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": critique_prompt},
            {
                "role": "user",
                "content": (
                    f"Question:\n{question}\n\n"
                    f"Schema:\n{schema_text}\n\n"
                    f"SQL:\n{sql}"
                ),
            },
        ],
    )
    content = response.choices[0].message.content or ""
    return _parse_json(content)


def query_llm(schema: dict, question: str) -> dict:
    schema_text = _schema_to_text(schema)
    client = _get_client()

    response = client.chat.completions.create(
        model=DEFAULT_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": build_system_prompt(schema_text)},
            {"role": "user", "content": question},
        ],
    )
    raw = response.choices[0].message.content or ""
    result = _parse_json(raw)

    if "sql" not in result or "summary" not in result:
        raise ValueError("Missing required keys in LLM response")

    critique = _critique_sql(client, schema_text, question, result["sql"])
    if critique.get("valid") is False:
        corrected_sql = critique.get("corrected_sql")
        if not corrected_sql:
            raise ValueError("Critique response missing corrected_sql")

        reason = critique.get("reason") or "SQL critique requested a correction."
        logger.warning("SQL critique corrected generated SQL: %s", reason)
        result["sql"] = corrected_sql
        result["critique_triggered"] = True
    else:
        result["critique_triggered"] = False

    return result
