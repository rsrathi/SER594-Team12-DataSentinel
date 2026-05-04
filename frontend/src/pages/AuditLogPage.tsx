import { useEffect, useState } from "react";
import { downloadAuditLogReport, listAuditLogs, AuditExportFormat, AuditLogResponse } from "../services/auditLog";
import { IconDownload, IconSearch } from "../components/Icons";

export default function AuditLogPage() {
  const [logs, setLogs] = useState<AuditLogResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState<AuditExportFormat | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);

    listAuditLogs()
      .then((data) => setLogs(data))
      .catch(() => setError("Failed to load audit history. Please refresh."))
      .finally(() => setLoading(false));
  }, []);

  const handleExport = async (format: AuditExportFormat) => {
    setExporting(format);
    setError(null);
    try {
      await downloadAuditLogReport(format);
    } catch {
      setError("Failed to download audit report. Please try again.");
    } finally {
      setExporting(null);
    }
  };

  return (
    <>
      <div className="page-header page-header-row">
        <div>
          <h1>Query Audit Log</h1>
          <p>Review your past questions, SQL, results, status, and generated summaries.</p>
        </div>
        <div className="page-actions">
          <button
            type="button"
            className="action-btn"
            onClick={() => handleExport("xlsx")}
            disabled={loading || exporting !== null}
            title="Download Excel report"
          >
            <IconDownload size={16} /> {exporting === "xlsx" ? "Exporting..." : "Excel"}
          </button>
          <button
            type="button"
            className="action-btn secondary"
            onClick={() => handleExport("pdf")}
            disabled={loading || exporting !== null}
            title="Download PDF report"
          >
            <IconDownload size={16} /> {exporting === "pdf" ? "Exporting..." : "PDF"}
          </button>
        </div>
      </div>

      <div className="card" style={{ padding: 20 }}>
        {error && <div className="error-msg">{error}</div>}

        {loading ? (
          <div className="empty-state" style={{ padding: 48 }}>
            <div className="empty-icon"><span className="spinner" /></div>
            <p>Loading your audit log…</p>
          </div>
        ) : logs.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon"><IconSearch size={48} color="#d1d5db" /></div>
            <p>No audit records found yet. Run a query to populate the log.</p>
          </div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className="result-table" style={{ minWidth: 980 }}>
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Dataset</th>
                  <th>Question</th>
                  <th>Summary</th>
                  <th>SQL</th>
                  <th>Rows</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log) => (
                  <tr key={log.id}>
                    <td>{new Date(log.created_at).toLocaleString()}</td>
                    <td>{log.dataset_filename || `Dataset #${log.dataset_id}`}</td>
                    <td>{log.question}</td>
                    <td style={{ maxWidth: 260, whiteSpace: "break-spaces" }}>{log.summary || "No summary available."}</td>
                    <td>
                      <pre
                        className="sql-block"
                        style={{ margin: 0, maxHeight: 180, overflow: "auto", whiteSpace: "pre-wrap" }}
                      >
                        {log.sql_generated}
                      </pre>
                    </td>
                    <td>{log.row_count_returned.toLocaleString()}</td>
                    <td>
                      <span
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          padding: "6px 10px",
                          borderRadius: 999,
                          fontSize: "0.78rem",
                          fontWeight: 700,
                          background: log.status === "Completed" ? "#ecfdf5" : "#fef3c7",
                          color: log.status === "Completed" ? "#166534" : "#92400e",
                        }}
                      >
                        {log.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
