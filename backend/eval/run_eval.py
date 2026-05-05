"""
AI Evaluation Module — DataSentinel
====================================
Metrics
-------
1. SQL Correctness Rate
   Fraction of generated SQL queries that execute without error
   and return at least one row.

2. Precision@K (RAG context relevance)
   For each query, the top-K retrieved context chunks are checked.
   A chunk is considered relevant if it contains at least one of the
   expected column names for that query.  Precision@K is the fraction
   of the K chunks that are relevant.

Usage
-----
    cd backend
    python -m eval.run_eval --fixture eval/fixtures/sample_queries.json [--k 5] [--baseline]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Make sure the backend package is importable when run as a module from the
# backend/ directory.
# ---------------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Load .env so settings work without a running server
from dotenv import load_dotenv  # type: ignore

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

import duckdb
import pandas as pd

from app.services.ingestion import extract_schema, load_dataframe, schema_to_text
from app.services.llm import build_system_prompt, query_llm
from app.services.rag import retrieve_context
from app.services.sql_runner import normalize_sql_for_duckdb


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _execute_sql_against_file(file_path: str, sql: str) -> list[dict[str, Any]]:
    """Run *sql* against *file_path* using DuckDB in-process."""
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(path)
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    con = duckdb.connect()
    con.register("df", df)
    result = con.execute(sql).fetchdf()
    return result.to_dict(orient="records")


def _precision_at_k(chunks: list[str], expected_columns: list[str], k: int) -> float:
    """Return fraction of top-k chunks that mention at least one expected column."""
    if not chunks:
        return 0.0
    top_k = chunks[:k]
    hits = sum(
        1
        for chunk in top_k
        if any(col.lower() in chunk.lower() for col in expected_columns)
    )
    return hits / len(top_k)


# ---------------------------------------------------------------------------
# Per-sample evaluation
# ---------------------------------------------------------------------------

def evaluate_sample(
    dataset_file: str,
    question: str,
    expected_columns: list[str],
    k: int,
    dataset_id: int,
    use_rag: bool,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "question": question,
        "dataset_file": dataset_file,
        "sql_correct": False,
        "precision_at_k": 0.0,
        "rows_returned": 0,
        "sql": "",
        "error": None,
    }

    try:
        df = load_dataframe(Path(dataset_file))
        schema = extract_schema(df)
        schema_text = schema_to_text(Path(dataset_file).name, schema)
        schema_columns = [c["name"] for c in schema]

        if use_rag:
            context_chunks = retrieve_context(dataset_id, question, n_results=k)
        else:
            context_chunks = []

        result["precision_at_k"] = _precision_at_k(context_chunks, expected_columns, k)

        system_prompt = build_system_prompt(schema_text, context_chunks)
        llm_result = query_llm(system_prompt, question)
        sql = normalize_sql_for_duckdb(llm_result["sql"], schema_columns)
        result["sql"] = sql

        rows = _execute_sql_against_file(dataset_file, sql)
        result["rows_returned"] = len(rows)
        result["sql_correct"] = len(rows) >= 1

    except Exception as exc:
        result["error"] = str(exc)

    return result


# ---------------------------------------------------------------------------
# Baseline: direct LLM call with no RAG context
# ---------------------------------------------------------------------------

def evaluate_baseline_sample(
    dataset_file: str,
    question: str,
    k: int,
) -> dict[str, Any]:
    return evaluate_sample(
        dataset_file=dataset_file,
        question=question,
        expected_columns=[],
        k=k,
        dataset_id=-1,
        use_rag=False,
    )


# ---------------------------------------------------------------------------
# Aggregate metrics
# ---------------------------------------------------------------------------

def compute_metrics(results: list[dict[str, Any]]) -> dict[str, float]:
    total = len(results)
    if total == 0:
        return {"sql_correctness_rate": 0.0, "mean_precision_at_k": 0.0, "total": 0}

    correct = sum(1 for r in results if r["sql_correct"])
    avg_precision = sum(r["precision_at_k"] for r in results) / total

    return {
        "sql_correctness_rate": correct / total,
        "mean_precision_at_k": avg_precision,
        "total": total,
        "correct_count": correct,
    }


def print_report(
    label: str,
    results: list[dict[str, Any]],
    metrics: dict[str, float],
) -> None:
    sep = "=" * 70
    print(f"\n{sep}")
    print(f"  {label}")
    print(sep)
    for i, r in enumerate(results, 1):
        status = "PASS" if r["sql_correct"] else "FAIL"
        p_at_k = f"{r['precision_at_k']:.2f}"
        q = textwrap.shorten(r["question"], width=55)
        print(f"  [{i:2d}] {status}  P@K={p_at_k}  {q}")
        if r["error"]:
            print(f"        ERROR: {r['error']}")
        elif r["sql"]:
            sql_short = textwrap.shorten(r["sql"], width=65)
            print(f"        SQL:   {sql_short}")
    print()
    print(f"  SQL Correctness Rate : {metrics['sql_correctness_rate']:.1%}  ({int(metrics['correct_count'])}/{int(metrics['total'])})")
    print(f"  Mean Precision@K     : {metrics['mean_precision_at_k']:.3f}")
    print(sep)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="DataSentinel AI Evaluation")
    parser.add_argument(
        "--fixture",
        default="eval/fixtures/sample_queries.json",
        help="Path to the JSON fixture file (default: eval/fixtures/sample_queries.json)",
    )
    parser.add_argument(
        "--k",
        type=int,
        default=5,
        help="K for Precision@K (default: 5)",
    )
    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Also run baseline (no-RAG) evaluation for comparison",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional path to write JSON results",
    )
    args = parser.parse_args()

    fixture_path = Path(args.fixture)
    if not fixture_path.exists():
        print(f"Fixture file not found: {fixture_path}")
        sys.exit(1)

    fixtures = json.loads(fixture_path.read_text())

    # RAG evaluation — assign a synthetic dataset_id per unique file so that
    # ChromaDB indexing is scoped correctly.  For the eval we inline index.
    from app.services.rag import index_dataset_schema  # noqa: PLC0415

    file_to_id: dict[str, int] = {}
    for i, entry in enumerate(fixtures):
        f = entry["dataset_file"]
        if f not in file_to_id:
            did = i + 1
            file_to_id[f] = did
            try:
                df = load_dataframe(Path(f))
                schema = extract_schema(df)
                schema_text = schema_to_text(Path(f).name, schema)
                index_dataset_schema(did, schema_text)
            except Exception as exc:
                print(f"WARNING: Could not index {f}: {exc}")

    print(f"\nRunning RAG evaluation on {len(fixtures)} sample(s)…")
    rag_results = [
        evaluate_sample(
            dataset_file=entry["dataset_file"],
            question=entry["question"],
            expected_columns=entry.get("expected_columns", []),
            k=args.k,
            dataset_id=file_to_id[entry["dataset_file"]],
            use_rag=True,
        )
        for entry in fixtures
    ]
    rag_metrics = compute_metrics(rag_results)
    print_report("RAG Pipeline", rag_results, rag_metrics)

    output_data: dict[str, Any] = {"rag": {"metrics": rag_metrics, "results": rag_results}}

    if args.baseline:
        print(f"\nRunning baseline (no-RAG) evaluation on {len(fixtures)} sample(s)…")
        baseline_results = [
            evaluate_baseline_sample(
                dataset_file=entry["dataset_file"],
                question=entry["question"],
                k=args.k,
            )
            for entry in fixtures
        ]
        baseline_metrics = compute_metrics(baseline_results)
        print_report("Baseline (no RAG)", baseline_results, baseline_metrics)

        # Delta comparison
        delta_correctness = rag_metrics["sql_correctness_rate"] - baseline_metrics["sql_correctness_rate"]
        delta_precision = rag_metrics["mean_precision_at_k"] - baseline_metrics["mean_precision_at_k"]
        print("\n  RAG vs Baseline delta:")
        print(f"    SQL Correctness Rate : {delta_correctness:+.1%}")
        print(f"    Mean Precision@K     : {delta_precision:+.3f}")

        output_data["baseline"] = {"metrics": baseline_metrics, "results": baseline_results}

    if args.output:
        out_path = Path(args.output)
        out_path.write_text(json.dumps(output_data, indent=2, default=str))
        print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()
