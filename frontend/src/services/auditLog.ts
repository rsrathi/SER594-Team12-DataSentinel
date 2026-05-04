import api from "./api";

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
}

export const listAuditLogs = async (page = 1, pageSize = 50): Promise<AuditLogResponse[]> => {
  const response = await api.get<AuditLogResponse[]>("/audit-log", {
    params: { page, page_size: pageSize },
  });
  return response.data;
};
