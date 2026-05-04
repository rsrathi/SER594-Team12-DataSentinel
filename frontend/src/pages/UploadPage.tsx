import { FormEvent, useState } from "react";
import { uploadDataset } from "../services/datasets";
import { IconUpload, IconFile } from "../components/Icons";

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!file) {
      setError("Please select a dataset file to upload.");
      return;
    }

    setLoading(true);
    setError(null);
    setMessage(null);

    try {
      const dataset = await uploadDataset(file);
      setMessage(`Uploaded ${dataset.filename} (${dataset.row_count} rows) successfully.`);
      setFile(null);
      (event.target as HTMLFormElement).reset();
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      const status = err.response?.status;
      if (typeof detail === "string") {
        setError(detail);
      } else if (status) {
        setError(`Upload failed with status ${status}. Please try again.`);
      } else {
        setError("Upload failed. Check that the backend is running and you are logged in.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <div className="page-header">
        <h1>Upload Dataset</h1>
        <p>Upload a CSV or Excel file to start querying it with natural language.</p>
      </div>

      <div className="card">
        <form onSubmit={handleSubmit}>
          <label
            className="upload-zone"
            htmlFor="file-input"
            style={{ display: "block", cursor: "pointer" }}
          >
            <div className="upload-icon" style={{ display: "flex", justifyContent: "center" }}>
              <IconUpload size={48} color="#9ca3af" />
            </div>
            <p><strong>Click to choose a file</strong></p>
            <p>or drag and drop here</p>
            <small>Supported: CSV, XLSX, XLS</small>
          </label>
          <input
            id="file-input"
            type="file"
            accept=".csv,.xlsx,.xls"
            style={{ display: "none" }}
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />

          {file && (
            <div className="selected-file">
              <IconFile size={18} color="#059669" />
              <span>{file.name}</span>
              <span style={{ marginLeft: "auto", color: "#9ca3af", fontSize: "0.8rem" }}>
                {(file.size / 1024).toFixed(1)} KB
              </span>
            </div>
          )}

          {error && <div className="error-msg" style={{ marginTop: 16 }}>{error}</div>}
          {message && <div className="success-msg" style={{ marginTop: 16 }}>{message}</div>}

          <button
            type="submit"
            className="run-query-btn"
            style={{ marginTop: 20 }}
            disabled={loading || !file}
          >
            {loading ? (<><span className="spinner" />Uploading…</>) : (
              <span style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
                <IconUpload size={16} color="white" /> Upload Dataset
              </span>
            )}
          </button>
        </form>
      </div>
    </>
  );
}
