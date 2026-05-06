import json
from pathlib import Path

import pandas as pd

from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.user import User
from app.services.ingestion import extract_schema, schema_to_text
from app.services.anomaly_detection import analyze_rows
from app.services.llm import build_system_prompt, query_llm
from app.services.sql_runner import execute_sql, normalize_sql_for_duckdb


def test_audit_log_model_exposes_status_and_dataset_filename(db_session):
    user = User(email="model@example.com", hashed_password="hashed", user_type="normal")
    db_session.add(user)
    db_session.flush()
    dataset = Dataset(
        user_id=user.id,
        filename="model.csv",
        original_filename="model.csv",
        file_path="/tmp/model.csv",
        schema_json="[]",
        row_count=3,
    )
    db_session.add(dataset)
    db_session.flush()

    log = AuditLog(
        user_id=user.id,
        dataset_id=dataset.id,
        question="How many rows?",
        sql_generated="SELECT COUNT(*) FROM df",
        summary="Counts rows.",
        critique_triggered=True,
        row_count_returned=1,
    )
    db_session.add(log)
    db_session.commit()
    db_session.refresh(log)

    assert log.status == "Critique: No Change"
    assert log.dataset_filename == "model.csv"


def test_extract_schema_and_schema_to_text_include_samples_and_nullability():
    df = pd.DataFrame({"name": ["alpha", "beta"], "score": [1.5, None]})

    schema = extract_schema(df)
    schema_text = schema_to_text("scores.csv", schema)

    score_column = next(column for column in schema if column["name"] == "score")
    assert score_column["nullable"] is True
    assert score_column["sample_values"] == ["1.5"]
    assert "Dataset: scores.csv" in schema_text
    assert "score" in schema_text


def test_normalize_sql_quotes_special_columns_and_accepts_pandas_index():
    columns = pd.Index(["total cost", "name"])

    sql = normalize_sql_for_duckdb("SELECT `total cost`, name FROM df", columns)

    assert '"total cost"' in sql
    assert "`" not in sql


def test_execute_sql_runs_against_uploaded_csv(tmp_path):
    csv_path = tmp_path / "rows.csv"
    csv_path.write_text("name,value\nalpha,1\nbeta,2\n", encoding="utf-8")

    rows = execute_sql(str(csv_path), "SELECT name, value FROM df ORDER BY value DESC")

    assert rows == [{"name": "beta", "value": 2}, {"name": "alpha", "value": 1}]


def test_build_system_prompt_includes_schema_context_and_rules():
    prompt = build_system_prompt(
        "Dataset: demo.csv\nColumns:\n- score",
        ["Only include active records."],
    )

    assert "Dataset: demo.csv" in prompt
    assert "Only include active records." in prompt
    assert "Return ONLY a JSON object" in prompt


def test_query_llm_retries_after_invalid_json(monkeypatch):
    calls = []

    class FakeLLMClient:
        def chat(self, messages, max_tokens=2048):
            calls.append(messages)
            if len(calls) == 1:
                return "not json"
            return json.dumps({"sql": "SELECT * FROM df", "summary": "Returns rows."})

    monkeypatch.setattr("app.services.llm.get_llm_client", lambda: FakeLLMClient())

    result = query_llm("system prompt", "question")

    assert result == {"sql": "SELECT * FROM df", "summary": "Returns rows."}
    assert len(calls) == 2


def test_analyze_rows_detects_nulls_duplicates_and_outliers():
    rows = [
        {"name": "a", "score": 1, "note": "ok"},
        {"name": "a", "score": 1, "note": "ok"},
        {"name": "b", "score": 2, "note": None},
        {"name": "c", "score": 3, "note": None},
        {"name": "d", "score": 100, "note": None},
    ]

    report = analyze_rows(rows)

    assert report["anomaly_count"] >= 3
    assert "score" in report["flagged_columns"]
    assert "note" in report["flagged_columns"]
    assert any(item["type"] == "duplicate_rows" for item in report["anomaly_details"])
    assert any(item["type"] == "high_null_ratio" for item in report["anomaly_details"])
    assert any(item["type"] == "numeric_outlier" for item in report["anomaly_details"])
