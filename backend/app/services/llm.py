import json

import anthropic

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
- "sql" must be a single valid SQL SELECT statement (use the table name "df").
- "summary" must be 1-2 plain English sentences explaining the result.
- Do not include markdown, code fences, or any other text outside the JSON.

Example response:
{{"sql": "SELECT product, SUM(revenue) FROM df GROUP BY product ORDER BY SUM(revenue) DESC LIMIT 5", "summary": "This query returns the top 5 products by total revenue."}}"""


def query_llm(system_prompt: str, user_question: str) -> dict:
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    message = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": user_question}],
    )
    raw = message.content[0].text.strip()
    try:
        result = json.loads(raw)
        if "sql" not in result or "summary" not in result:
            raise ValueError("Missing required keys")
        return result
    except (json.JSONDecodeError, ValueError):
        # Self-critique: retry once if response is malformed
        correction = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=512,
            system="You must return ONLY a valid JSON object with keys 'sql' and 'summary'. No other text.",
            messages=[
                {"role": "user", "content": user_question},
                {"role": "assistant", "content": raw},
                {"role": "user", "content": "Your response was not valid JSON. Return ONLY the JSON object."},
            ],
        )
        return json.loads(correction.content[0].text.strip())
