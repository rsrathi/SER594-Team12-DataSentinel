import json

from groq import Groq

from app.core.config import settings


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
