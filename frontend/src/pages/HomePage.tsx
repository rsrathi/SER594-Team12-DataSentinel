import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  listDatasets,
  deleteDataset,
  DatasetResponse,
  validateDatasetSchema,
  ExpectedSchemaColumnPayload,
  SchemaValidateResponse,
} from "../services/datasets";
import {
  IconDatabase,
  IconChat,
  IconBarChart,
  IconUpload,
  IconChevronRight,
  IconClose,
  IconSun,
  IconTrash,
} from "../components/Icons";

function DatasetModal({
  dataset,
  onClose,
  onDelete,
}: {
  dataset: DatasetResponse;
  onClose: () => void;
  onDelete: (id: number) => Promise<void>;
}) {
  const EXAMPLE_EXPECTED_SCHEMA = `[
  { "name": "id", "dtype": "int64", "nullable": false },
  { "name": "name", "dtype": "object", "nullable": true }
]`;

  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [schemaJsonInput, setSchemaJsonInput] = useState(EXAMPLE_EXPECTED_SCHEMA);
  const [schemaChecking, setSchemaChecking] = useState(false);
  const [schemaCheckError, setSchemaCheckError] = useState<string | null>(null);
  const [schemaCheckResult, setSchemaCheckResult] = useState<SchemaValidateResponse | null>(null);

  useEffect(() => {
    const cols = Array.isArray(dataset.schema) ? dataset.schema : [];
    const suggested =
      cols.length > 0
        ? JSON.stringify(
            cols.map((c) => ({
              name: c.name,
              dtype: c.dtype,
              nullable: Boolean(c.nullable),
            })),
            null,
            2
          )
        : EXAMPLE_EXPECTED_SCHEMA;
    setSchemaJsonInput(suggested);
    setSchemaCheckError(null);
    setSchemaCheckResult(null);
  }, [dataset.id]);

  const handleDelete = async () => {
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    setDeleting(true);
    await onDelete(dataset.id);
    setDeleting(false);
  };

  const handleValidateSchema = async () => {
    setSchemaChecking(true);
    setSchemaCheckError(null);
    setSchemaCheckResult(null);
    try {
      const parsed = JSON.parse(schemaJsonInput) as unknown;
      if (!Array.isArray(parsed) || parsed.length === 0) {
        throw new Error("Paste a JSON array with at least one column object `{ \"name\": \"...\" }`.");
      }
      for (const entry of parsed) {
        if (typeof entry !== "object" || entry === null || !("name" in entry)) {
          throw new Error('Each column must be an object with a "name" field.');
        }
      }
      const result = await validateDatasetSchema(dataset.id, parsed as ExpectedSchemaColumnPayload[]);
      setSchemaCheckResult(result);
    } catch (e: unknown) {
      const msg =
        e instanceof SyntaxError ? "Invalid JSON — check commas and quoting." : (e as Error).message;
      setSchemaCheckError(msg);
    } finally {
      setSchemaChecking(false);
    }
  };

  const columns = Array.isArray(dataset.schema) ? dataset.schema : [];

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{dataset.filename}</h2>
          <button className="modal-close" onClick={onClose} aria-label="Close">
            <IconClose size={16} color="#6b7280" />
          </button>
        </div>
        <div className="modal-body">
          <p style={{ margin: "0 0 16px", fontSize: "0.875rem", color: "#6b7280" }}>
            <strong style={{ color: "#111827" }}>{dataset.row_count.toLocaleString()}</strong> rows &nbsp;·&nbsp;{" "}
            <strong style={{ color: "#111827" }}>{columns.length}</strong> columns
          </p>
          {columns.length > 0 ? (
            <table className="schema-table">
              <thead>
                <tr>
                  <th>Column</th>
                  <th>Type</th>
                  <th>Nullable</th>
                </tr>
              </thead>
              <tbody>
                {columns.map((col) => (
                  <tr key={col.name}>
                    <td style={{ fontWeight: 500 }}>{col.name}</td>
                    <td><span className="type-badge">{col.dtype}</span></td>
                    <td>{col.nullable ? "Yes" : "No"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p style={{ color: "#9ca3af", fontSize: "0.875rem" }}>No schema info available.</p>
          )}
          <div style={{ marginTop: 24, paddingTop: 20, borderTop: "1px solid #e5e7eb" }}>
            <p style={{ fontWeight: 600, marginBottom: 8 }}>Validate against expected schema</p>
            <p style={{ fontSize: "0.8rem", color: "#6b7280", marginBottom: 10 }}>
              Paste a JSON array of columns (optional <code>dtype</code>, <code>nullable</code>). Names must match the file exactly.
            </p>
            <textarea
              value={schemaJsonInput}
              onChange={(e) => setSchemaJsonInput(e.target.value)}
              rows={6}
              spellCheck={false}
              style={{
                width: "100%",
                fontFamily: "ui-monospace, monospace",
                fontSize: "0.8rem",
                padding: 12,
                borderRadius: 8,
                border: "1px solid #d1d5db",
                resize: "vertical",
                boxSizing: "border-box",
              }}
            />
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 10 }}>
              <button
                type="button"
                className="run-query-btn"
                style={{
                  flex: "0 0 auto",
                  paddingLeft: 18,
                  paddingRight: 18,
                  background: schemaChecking ? "#93c5af" : undefined,
                  cursor: schemaChecking ? "wait" : "pointer",
                  opacity: schemaChecking ? 0.85 : 1,
                }}
                disabled={schemaChecking}
                onClick={handleValidateSchema}
              >
                {schemaChecking ? "Checking…" : "Validate schema"}
              </button>
              {schemaCheckResult && (
                <span
                  style={{
                    fontSize: "0.85rem",
                    fontWeight: 600,
                    color: schemaCheckResult.aligned ? "#059669" : "#dc2626",
                  }}
                >
                  {schemaCheckResult.aligned ? "Aligned ✓" : "Mismatches found"}
                </span>
              )}
            </div>
            {schemaCheckError && (
              <div className="error-msg" style={{ marginTop: 12 }}>
                {schemaCheckError}
              </div>
            )}
            {schemaCheckResult && (
              <ul
                style={{
                  marginTop: 12,
                  paddingLeft: 18,
                  fontSize: "0.84rem",
                  color: "#374151",
                  lineHeight: 1.5,
                  maxHeight: 180,
                  overflowY: "auto",
                }}
              >
                {schemaCheckResult.messages.map((m, i) => (
                  <li key={i} style={{ marginBottom: 6 }}>
                    {m}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div style={{ display: "flex", gap: 10, marginTop: 20 }}>
            <Link
              to="/query"
              className="run-query-btn"
              style={{ flex: 1, textAlign: "center" }}
              onClick={onClose}
            >
              Query this dataset
            </Link>
            <button
              onClick={handleDelete}
              disabled={deleting}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 6,
                padding: "10px 16px",
                borderRadius: 8,
                border: "1.5px solid",
                borderColor: confirmDelete ? "#ef4444" : "#fca5a5",
                background: confirmDelete ? "#ef4444" : "#fff1f2",
                color: confirmDelete ? "white" : "#ef4444",
                fontWeight: 600,
                fontSize: "0.875rem",
                cursor: deleting ? "not-allowed" : "pointer",
                fontFamily: "inherit",
                whiteSpace: "nowrap",
                opacity: deleting ? 0.6 : 1,
              }}
            >
              <IconTrash size={14} color={confirmDelete ? "white" : "#ef4444"} />
              {deleting ? "Deleting…" : confirmDelete ? "Confirm delete" : "Delete"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function getTodayQueryCount(): number {
  const today = new Date().toISOString().slice(0, 10);
  return parseInt(localStorage.getItem(`datasentinel_queries_${today}`) || "0", 10);
}

export default function HomePage() {
  const [datasets, setDatasets] = useState<DatasetResponse[]>([]);
  const [selected, setSelected] = useState<DatasetResponse | null>(null);
  const [queriesRunToday, setQueriesRunToday] = useState<number>(getTodayQueryCount());

  useEffect(() => {
    listDatasets().then(setDatasets).catch(() => {});
    const handleVisibility = () => setQueriesRunToday(getTodayQueryCount());
    document.addEventListener("visibilitychange", handleVisibility);
    window.addEventListener("focus", handleVisibility);
    return () => {
      document.removeEventListener("visibilitychange", handleVisibility);
      window.removeEventListener("focus", handleVisibility);
    };
  }, []);

  const handleDelete = async (id: number) => {
    await deleteDataset(id);
    setDatasets((prev) => prev.filter((d) => d.id !== id));
    setSelected(null);
  };

  return (
    <>
      <div className="page-header">
        <h1 style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <IconSun size={28} color="#f59e0b" /> Welcome back!
        </h1>
        <p>Here's an overview of your DataSentinel workspace.</p>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon blue"><IconDatabase size={22} color="#2563eb" /></div>
          <div className="stat-info">
            <h3>{datasets.length}</h3>
            <p>Active Datasets</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon green"><IconChat size={22} color="#059669" /></div>
          <div className="stat-info">
            <h3>{queriesRunToday}</h3>
            <p>Queries Run Today</p>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon orange"><IconBarChart size={22} color="#d97706" /></div>
          <div className="stat-info">
            <h3>Groq</h3>
            <p>LLM Provider</p>
          </div>
        </div>
      </div>

      <div className="two-col">
        <div className="card">
          <p className="card-title">Your Datasets</p>
          {datasets.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon"><IconDatabase size={40} color="#d1d5db" /></div>
              <p>No datasets yet.</p>
              <p style={{ marginTop: 8 }}>
                <Link to="/upload" style={{ color: "#10b981", fontWeight: 600 }}>
                  Upload your first dataset →
                </Link>
              </p>
            </div>
          ) : (
            <ul style={{ margin: 0, padding: 0, listStyle: "none" }}>
              {datasets.map((d) => (
                <li key={d.id}>
                  <button className="dataset-row" onClick={() => setSelected(d)}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <div className="dataset-dot" />
                      <div>
                        <div style={{ fontSize: "0.9rem", fontWeight: 600, color: "#111827" }}>{d.filename}</div>
                        <div style={{ fontSize: "0.78rem", color: "#9ca3af" }}>
                          {d.row_count.toLocaleString()} rows · {Array.isArray(d.schema) ? d.schema.length : 0} columns
                        </div>
                      </div>
                    </div>
                    <IconChevronRight size={16} color="#9ca3af" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="card">
          <p className="card-title">Quick Actions</p>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <Link to="/upload" className="run-query-btn" style={{ textAlign: "center", display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
              <IconUpload size={16} color="white" /> Upload a Dataset
            </Link>
            <Link
              to="/query"
              className="run-query-btn"
              style={{ textAlign: "center", display: "flex", alignItems: "center", justifyContent: "center", gap: 8, background: "#2563eb" }}
            >
              <IconChat size={16} color="white" /> Ask Your Data
            </Link>
          </div>
          <div style={{ marginTop: 24 }}>
            <p className="card-title">How it works</p>
            {[
              { icon: <IconUpload size={16} color="#10b981" />, text: "Upload a CSV or Excel dataset" },
              { icon: <IconChat size={16} color="#10b981" />, text: "Ask a question in plain English" },
              { icon: <IconBarChart size={16} color="#10b981" />, text: "Get SQL, charts and a plain-language answer" },
            ].map(({ icon, text }, i) => (
              <div key={i} style={{ display: "flex", gap: 10, marginBottom: 10, alignItems: "flex-start" }}>
                <span style={{ marginTop: 2 }}>{icon}</span>
                <span style={{ fontSize: "0.875rem", color: "#4b5563" }}>{text}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {selected && <DatasetModal dataset={selected} onClose={() => setSelected(null)} onDelete={handleDelete} />}
    </>
  );
}

