import api from "./api";

export interface AuthRequest {
  email: string;
  password: string;
  user_type?: string;
}

export interface TokenResponse {
  access_token: string;
}

export const registerUser = async (payload: AuthRequest): Promise<TokenResponse> => {
  const response = await api.post<TokenResponse>("/auth/signup", payload);
  return response.data;
};

export const loginUser = async (payload: AuthRequest): Promise<TokenResponse> => {
  const response = await api.post<TokenResponse>("/auth/login", payload);
  return response.data;
};
