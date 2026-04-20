import { FormEvent, useState } from "react";
import { uploadDataset } from "../services/datasets";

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
      setError(err.response?.data?.detail || "Upload failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="page-card">
      <h1>Dataset Upload</h1>
      <form className="form-card" onSubmit={handleSubmit}>
        <label className="form-field">
          <span>Select dataset file</span>
          <input
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </label>

        {error && <p className="error-message">{error}</p>}
        {message && <p className="success-message">{message}</p>}

        <button type="submit" className="primary-button" disabled={loading || !file}>
          {loading ? "Uploading…" : "Upload Dataset"}
        </button>
      </form>
    </section>
  );
}
