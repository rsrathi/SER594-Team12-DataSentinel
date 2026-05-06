import api from "./api";

export interface AnomalyDetailItem {
  type: string;
  column: string | null;
  message: string;
  affected_rows: number;
  example_values: any[];
}

export interface AuditLogResponse {
  id: number;
  user_id: number;
  dataset_id: number;
  dataset_filename: string | null;
  question: string;
  sql_generated: string;
  summary: string;
  status: string;
  critique_triggered: boolean;
  row_count_returned: number;
  created_at: string;
  anomaly_count: number;
  anomaly_summary: string;
  flagged_columns: string[];
  anomaly_details: AnomalyDetailItem[];
}

export type AuditExportFormat = "xlsx" | "pdf";

export const listAuditLogs = async (page = 1, pageSize = 50): Promise<AuditLogResponse[]> => {
  const response = await api.get<AuditLogResponse[]>("/audit-log", {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

export const downloadAuditLogReport = async (format: AuditExportFormat): Promise<void> => {
  const response = await api.get<Blob>("/audit-log/export", {
    params: { format },
    responseType: "blob",
  });

  const disposition = response.headers["content-disposition"];
  const filenameMatch = typeof disposition === "string"
    ? disposition.match(/filename="?([^"]+)"?/)
    : null;
  const filename = filenameMatch?.[1] || `audit-log.${format}`;
  const mimeType = format === "pdf"
    ? "application/pdf"
    : "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
  const blob = new Blob([response.data], { type: mimeType });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};
