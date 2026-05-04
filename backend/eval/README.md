# AI Evaluation Module

Evaluates the DataSentinel query pipeline on two quantitative metrics:

| Metric | Description |
|---|---|
| **SQL Correctness Rate** | Fraction of generated SQL queries that execute without error and return ≥1 row |
| **Precision@K** | For retrieval-augmented queries, fraction of top-K retrieved context chunks that contain at least one column name referenced in the generated SQL |

## Running

```bash
cd backend
python -m eval.run_eval --fixture eval/fixtures/sample_queries.json
```

Pass `--baseline` to also run the baseline (no-RAG, temperature-0 direct LLM call) for comparison.

## Fixture format

`eval/fixtures/sample_queries.json` is a JSON array of objects:

```json
[
  {
    "dataset_file": "path/to/file.csv",
    "question": "What is the average age?",
    "expected_columns": ["age"]
  }
]
```
