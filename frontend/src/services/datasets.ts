import api from "./api";

export interface DatasetResponse {
  id: number;
  filename: string;
  row_count: number;
  schema: Record<string, any>;
}

export interface QueryRequest {
  dataset_id: number;
  question: string;
}

export interface QueryResponse {
  dataset_id: number;
  question: string;
  sql: string;
  summary: string;
  rows: any[];
}

export const uploadDataset = async (file: File): Promise<DatasetResponse> => {
  const formData = new FormData();
  formData.append("file", file);

  const response = await api.post<DatasetResponse>("/datasets/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });

  return response.data;
};

export const listDatasets = async (): Promise<DatasetResponse[]> => {
  const response = await api.get<DatasetResponse[]>("/datasets");
  return response.data;
};

export const queryDataset = async (payload: QueryRequest): Promise<QueryResponse> => {
  const response = await api.post<QueryResponse>("/datasets/query", payload);
  return response.data;
};

export const deleteDataset = async (id: number): Promise<void> => {
  await api.delete(`/datasets/${id}`);
};