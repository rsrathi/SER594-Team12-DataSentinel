import abc
import json
import re
import threading

from app.core.config import settings


# ---------------------------------------------------------------------------
# Token usage tracking
# ---------------------------------------------------------------------------

_usage_lock = threading.Lock()
_token_usage: list[dict] = []


def get_token_usage_summary() -> dict:
    """Return aggregate token usage across all LLM calls in this process."""
    with _usage_lock:
        entries = list(_token_usage)
    if not entries:
        return {"total_calls": 0, "total_prompt_tokens": 0, "total_completion_tokens": 0, "total_tokens": 0}
    return {
        "total_calls": len(entries),
        "total_prompt_tokens": sum(u["prompt_tokens"] for u in entries),
        "total_completion_tokens": sum(u["completion_tokens"] for u in entries),
        "total_tokens": sum(u["total_tokens"] for u in entries),
    }


def _record_usage(prompt_tokens: int, completion_tokens: int, total_tokens: int) -> None:
    with _usage_lock:
        _token_usage.append({
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
        })


# ---------------------------------------------------------------------------
# Provider-agnostic LLM abstraction
# ---------------------------------------------------------------------------

class LLMClient(abc.ABC):
    """Provider-agnostic LLM interface. Swap providers by changing LLM_PROVIDER in config."""

    @abc.abstractmethod
    def chat(self, messages: list[dict], max_tokens: int = 2048) -> str:
        """Send a list of messages and return the assistant's reply as a string."""


class GroqLLMClient(LLMClient):
    """Groq implementation of LLMClient with automatic token tracking and one retry."""

    def __init__(self) -> None:
        from groq import Groq
        self._client = Groq(api_key=settings.GROQ_API_KEY)
        self._model = settings.GROQ_MODEL

    def chat(self, messages: list[dict], max_tokens: int = 2048) -> str:
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                response = self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    max_tokens=max_tokens,
                )
                usage = response.usage
                if usage:
                    _record_usage(usage.prompt_tokens, usage.completion_tokens, usage.total_tokens)
                return response.choices[0].message.content.strip()
            except Exception as exc:
                last_exc = exc
        raise RuntimeError(f"Groq API call failed after 2 attempts: {last_exc}") from last_exc


_PROVIDER_MAP: dict[str, type[LLMClient]] = {
    "groq": GroqLLMClient,
}


def get_llm_client() -> LLMClient:
    """Return an LLMClient instance for the configured provider."""
    provider = settings.LLM_PROVIDER.lower()
    cls = _PROVIDER_MAP.get(provider)
    if cls is None:
        raise ValueError(f"Unknown LLM provider: {provider!r}. Supported: {list(_PROVIDER_MAP)}")
    return cls()


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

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
    client = get_llm_client()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_question},
    ]
    raw = client.chat(messages, max_tokens=2048)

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
        raw2 = client.chat(messages, max_tokens=2048)
        return json.loads(raw2)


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
    client = get_llm_client()

    user_message = f"""SCHEMA:
{schema_text}

SQL TO VALIDATE:
{sql}"""

    messages = [
        {"role": "system", "content": _CRITIQUE_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    raw = client.chat(messages, max_tokens=1024)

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
