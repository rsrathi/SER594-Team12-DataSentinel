import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { listDatasets, queryDataset, DatasetResponse, QueryResponse } from "../services/datasets";
import { IconPlay, IconSearch, IconBarChart } from "../components/Icons";

const NUMERIC_DTYPES = ["int64", "float64", "int32", "float32", "number"];

function buildSuggestions(schema: any): string[] {
  const cols: Array<{ name: string; dtype: string }> = Array.isArray(schema) ? schema : [];
  const numericCols = cols.filter((c) => NUMERIC_DTYPES.includes(c.dtype));
  const labelCols = cols.filter((c) => !NUMERIC_DTYPES.includes(c.dtype));

  const suggestions: string[] = [];
  suggestions.push("Show the top 10 rows");
  suggestions.push("How many null values per column?");

  if (labelCols.length > 0)
    suggestions.push(`Count rows by ${labelCols[0].name}`);

  if (numericCols.length > 0)
    suggestions.push(`Show average ${numericCols[0].name}`);

  if (numericCols.length > 0 && labelCols.length > 0)
    suggestions.push(`Show ${numericCols[0].name} by ${labelCols[0].name}`);

  if (numericCols.length > 1)
    suggestions.push(`Compare ${numericCols[0].name} and ${numericCols[1].name}`);

  return suggestions.slice(0, 5);
}

function normalizeRows(rows: any[]): any[] {
  return rows.map((row) =>
    Object.fromEntries(
      Object.entries(row).map(([k, v]) => {
        if (v === null || v === undefined || v === "") return [k, v];
        const n = Number(v);
        return [k, isNaN(n) ? v : n];
      })
    )
  );
}

/** Decide if data is chartable: needs at least one numeric + one label column */
function detectChartData(rows: any[]): { labelKey: string; numericKeys: string[]; chartRows: any[]; isCategorical: boolean } | null {
  if (!rows || rows.length === 0) return null;
  const normalized = normalizeRows(rows);
  const keys = Object.keys(normalized[0]);
  const numericKeys = keys.filter((k) => normalized.every((r) => r[k] === null || r[k] === undefined || typeof r[k] === "number"));
  const labelKeys = keys.filter((k) => !numericKeys.includes(k));
  if (numericKeys.length === 0) return null;
  // If no label column, use row index as label
  const labelKey = labelKeys.length > 0 ? labelKeys[0] : "__index__";
  const isCategorical = labelKeys.length > 0; // string labels = categorical, index = numeric sequence
  const chartRows = labelKeys.length > 0
    ? normalized
    : normalized.map((r, i) => ({ __index__: i + 1, ...r }));
  return { labelKey, numericKeys: numericKeys.slice(0, 3), chartRows, isCategorical };
}

const CHART_COLORS = ["#10b981", "#2563eb", "#f59e0b", "#ef4444"];

export default function QueryPage() {
  const [datasets, setDatasets] = useState<DatasetResponse[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<number | null>(null);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [chartType, setChartType] = useState<"bar" | "line">("bar");

  const suggestionChips = useMemo(() => {
    const dataset = datasets.find((d) => d.id === selectedDatasetId);
    return dataset ? buildSuggestions(dataset.schema) : [];
  }, [datasets, selectedDatasetId]);

  useEffect(() => {
    listDatasets()
      .then((data) => {
        setDatasets(data);
        if (data.length > 0) setSelectedDatasetId(data[0].id);
      })
      .catch(() => setError("Failed to load datasets."));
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
      // Increment today's query count in localStorage
      const today = new Date().toISOString().slice(0, 10);
      const key = `datasentinel_queries_${today}`;
      localStorage.setItem(key, String((parseInt(localStorage.getItem(key) || "0", 10) + 1)));
    } catch (err: any) {
      setError(err.response?.data?.detail || "Query failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const chartInfo = result ? detectChartData(result.rows) : null;

  return (
    <>
      <div className="page-header">
        <h1>Ask Your Data</h1>
        <p>Select a dataset, ask a question in plain English, and get SQL + charts + answers back.</p>
      </div>

      <div className="two-col">
        {/* ── Left: Input panel ── */}
        <div className="card">
          <form onSubmit={handleSubmit}>
            <p className="step-label">Step 1 — Choose your dataset</p>
            <select
              className="dataset-select"
              value={selectedDatasetId || ""}
              onChange={(e) => setSelectedDatasetId(Number(e.target.value) || null)}
              required
            >
              <option value="">Choose a dataset…</option>
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.filename} ({d.row_count.toLocaleString()} rows)
                </option>
              ))}
            </select>

            <p className="step-label" style={{ marginTop: 16 }}>Step 2 — Ask a question</p>
            <textarea
              className="query-textarea"
              rows={4}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder='e.g., "What is the average age of female survivors?"'
              required
            />

            <p className="step-label" style={{ marginTop: 12 }}>Suggestions</p>
            <div className="chip-row">
              {suggestionChips.map((chip) => (
                <button key={chip} type="button" className="chip" onClick={() => setQuestion(chip)}>
                  {chip}
                </button>
              ))}
            </div>

            {error && <div className="error-msg">{error}</div>}

            <button type="submit" className="run-query-btn" disabled={loading}>
              {loading ? (
                <><span className="spinner" />Analysing…</>
              ) : (
                <span style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
                  <IconPlay size={14} color="white" /> Run Query
                </span>
              )}
            </button>
          </form>
        </div>

        {/* ── Right: Results panel ── */}
        <div className="card">
          <p className="card-title">Your Answers &amp; Insights</p>

          {!result && !loading && (
            <div className="empty-state">
              <div className="empty-icon"><IconSearch size={40} color="#d1d5db" /></div>
              <p>Results will appear here after you run a query.</p>
            </div>
          )}

          {loading && (
            <div className="empty-state">
              <div className="empty-icon">
                <span className="spinner" style={{ width: 32, height: 32, borderWidth: 3, borderColor: "#d1d5db", borderTopColor: "#10b981" }} />
              </div>
              <p style={{ marginTop: 12 }}>Generating SQL and running query…</p>
            </div>
          )}

          {result && (
            <>
              <p className="result-label">Result Summary</p>
              <p className="summary-box">{result.summary}</p>

              <p className="result-label" style={{ marginTop: 14 }}>Anomaly Detection</p>
              <div className="summary-box" style={{ borderLeft: "4px solid #f59e0b" }}>
                <strong>Signals found:</strong> {result.anomaly_count}
                <br />
                <span>{result.anomaly_summary || "No anomaly summary available."}</span>
                {result.flagged_columns.length > 0 && (
                  <>
                    <br />
                    <span><strong>Flagged columns:</strong> {result.flagged_columns.join(", ")}</span>
                  </>
                )}
              </div>

              {result.anomaly_details.length > 0 && (
                <ul style={{ marginTop: 8, color: "#6b7280", fontSize: "0.86rem", paddingLeft: 18 }}>
                  {result.anomaly_details.slice(0, 4).map((item, idx) => (
                    <li key={`${item.type}-${idx}`}>{item.message}</li>
                  ))}
                </ul>
              )}

              <p className="result-label">Generated SQL</p>
              <pre className="sql-block">{result.sql}</pre>

              {/* Chart section */}
              {chartInfo && (
                <div className="chart-container">
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                    <p className="result-label" style={{ margin: 0, display: "flex", alignItems: "center", gap: 6 }}>
                      <IconBarChart size={14} color="#6b7280" /> Chart
                    </p>
                    <div style={{ display: "flex", gap: 6 }}>
                      {((["bar", "line"] as const)
                        .filter((t) => t === "bar" || !chartInfo.isCategorical)
                      ).map((t) => (
                        <button
                          key={t}
                          onClick={() => setChartType(t)}
                          style={{
                            padding: "4px 12px",
                            borderRadius: 6,
                            border: "1.5px solid",
                            borderColor: chartType === t ? "#10b981" : "#e5e7eb",
                            background: chartType === t ? "#ecfdf5" : "white",
                            color: chartType === t ? "#059669" : "#6b7280",
                            fontSize: "0.78rem",
                            fontWeight: 600,
                            cursor: "pointer",
                            fontFamily: "inherit",
                          }}
                        >
                          {t.charAt(0).toUpperCase() + t.slice(1)}
                        </button>
                      ))}
                    </div>
                  </div>
                  <ResponsiveContainer width="100%" height={220}>
                    {chartType === "bar" ? (
                      <BarChart data={chartInfo.chartRows} margin={{ top: 4, right: 8, left: -10, bottom: 4 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                        <XAxis dataKey={chartInfo.labelKey} tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                        <Legend wrapperStyle={{ fontSize: 12 }} />
                        {chartInfo.numericKeys.map((key, i) => (
                          <Bar key={key} dataKey={key} fill={CHART_COLORS[i % CHART_COLORS.length]} radius={[4, 4, 0, 0]} />
                        ))}
                      </BarChart>
                    ) : (
                      <LineChart data={chartInfo.chartRows} margin={{ top: 4, right: 24, left: -10, bottom: 4 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                        <XAxis dataKey={chartInfo.labelKey} tick={{ fontSize: 11 }} padding={{ left: 20, right: 20 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                        <Legend wrapperStyle={{ fontSize: 12 }} />
                        {chartInfo.numericKeys.map((key, i) => (
                          <Line key={key} type="monotone" dataKey={key} stroke={CHART_COLORS[i % CHART_COLORS.length]} strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                        ))}
                      </LineChart>
                    )}
                  </ResponsiveContainer>
                </div>
              )}

              {result.rows.length > 0 && (
                <>
                  <p className="result-label" style={{ marginTop: chartInfo ? 20 : 16 }}>Sample Data</p>
                  <div style={{ overflowX: "auto" }}>
                    <table className="result-table">
                      <thead>
                        <tr>
                          {Object.keys(result.rows[0]).map((key) => (
                            <th key={key}>{key}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {result.rows.slice(0, 10).map((row, i) => (
                          <tr key={i}>
                            {Object.values(row).map((val, j) => (
                              <td key={j}>{String(val)}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {result.rows.length > 10 && (
                    <p style={{ fontSize: "0.8rem", color: "#9ca3af", marginTop: 8 }}>
                      Showing 10 of {result.rows.length} rows
                    </p>
                  )}
                </>
              )}
            </>
          )}
        </div>
      </div>
    </>
  );
}

