import api from "./api";

export interface DatasetColumnInfo {
  name: string;
  dtype: string;
  nullable: boolean;
  sample_values?: string[];
}

export interface DatasetResponse {
  id: number;
  filename: string;
  row_count: number;
  schema: DatasetColumnInfo[];
}

export interface ExpectedSchemaColumnPayload {
  name: string;
  dtype?: string | null;
  nullable?: boolean | null;
}

export interface SchemaValidateResponse {
  aligned: boolean;
  dataset_id: number;
  dataset_filename: string;
  expected_column_count: number;
  uploaded_column_count: number;
  duplicate_expected_names: string[];
  missing_columns: string[];
  extra_columns: string[];
  dtype_mismatches: Array<{
    column_name: string;
    expected_dtype: string;
    uploaded_dtype: string;
    expected_normalized: string;
    uploaded_normalized: string;
  }>;
  nullable_mismatches: Array<{
    column_name: string;
    expected_nullable: boolean;
    uploaded_nullable: boolean;
  }>;
  messages: string[];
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
  anomaly_count: number;
  flagged_columns: string[];
  anomaly_summary: string;
  anomaly_details: Array<{
    type: string;
    column: string | null;
    message: string;
    affected_rows: number;
  }>;
}

export const uploadDataset = async (file: File): Promise<DatasetResponse> => {
  const formData = new FormData();
  formData.append("file", file);

  const response = await api.post<DatasetResponse>("/datasets/upload", formData);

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

export const validateDatasetSchema = async (
  datasetId: number,
  expectedSchema: ExpectedSchemaColumnPayload[]
): Promise<SchemaValidateResponse> => {
  const response = await api.post<SchemaValidateResponse>(
    `/datasets/${datasetId}/schema/validate`,
    { expected_schema: expectedSchema }
  );
  return response.data;
};
