export default function QueryPage() {
  return (
    <section className="page-card">
      <h1>Query</h1>
      <p>
        The query page is scaffolded. Next step: add dataset selection, question input, and POST to <code>/datasets/query</code>.
      </p>
    </section>
  );
}
import { FormEvent, useEffect, useState } from "react";
import { listDatasets, queryDataset, DatasetResponse, QueryResponse } from "../services/datasets";

export default function QueryPage() {
  const [datasets, setDatasets] = useState<DatasetResponse[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<number | null>(null);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);

  useEffect(() => {
    const fetchDatasets = async () => {
      try {
        const data = await listDatasets();
        setDatasets(data);
      } catch (err) {
        setError("Failed to load datasets.");
      }
    };
    fetchDatasets();
  }, []);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selectedDatasetId || !question.trim()) {
      setError("Please select a dataset and enter a question.");
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await queryDataset({ dataset_id: selectedDatasetId, question });
      setResult(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Query failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="page-card">
      <h1>Query Dataset</h1>
      <form className="form-card" onSubmit={handleSubmit}>
        <label className="form-field">
          <span>Select Dataset</span>
          <select
            value={selectedDatasetId || ""}
            onChange={(event) => setSelectedDatasetId(Number(event.target.value) || null)}
            required
          >
            <option value="">Choose a dataset...</option>
            {datasets.map((dataset) => (
              <option key={dataset.id} value={dataset.id}>
                {dataset.filename} ({dataset.row_count} rows)
              </option>
            ))}
          </select>
        </label>

        <label className="form-field">
          <span>Question</span>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="e.g., What is the average price?"
            required
            rows={3}
          />
        </label>

        {error && <p className="error-message">{error}</p>}

        <button type="submit" className="primary-button" disabled={loading}>
          {loading ? "Querying..." : "Run Query"}
        </button>
      </form>

      {result && (
        <div className="query-result">
          <h2>Query Result</h2>
          <p><strong>Question:</strong> {result.question}</p>
          <p><strong>Generated SQL:</strong></p>
          <pre className="sql-code">{result.sql}</pre>
          <p><strong>Summary:</strong> {result.summary}</p>
          {result.rows.length > 0 && (
            <>
              <p><strong>Sample Rows:</strong></p>
              <table className="result-table">
                <thead>
                  <tr>
                    {Object.keys(result.rows[0]).map((key) => (
                      <th key={key}>{key}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.rows.slice(0, 10).map((row, index) => (
                    <tr key={index}>
                      {Object.values(row).map((value, i) => (
                        <td key={i}>{String(value)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              {result.rows.length > 10 && <p>... and {result.rows.length - 10} more rows</p>}
            </>
          )}
        </div>
      )}
    </section>
  );
}
