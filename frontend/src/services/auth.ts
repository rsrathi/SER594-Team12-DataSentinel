import api, { setAuthToken } from "./api";

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload extends LoginPayload {
  user_type: string;
}

export interface TokenResponse {
  access_token: string;
  token_type?: string;
}

const TOKEN_STORAGE_KEY = "datasentinel_token";

export const getStoredToken = () => {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
};

export const storeToken = (token: string) => {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
  setAuthToken(token);
};

export const clearToken = () => {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  setAuthToken(null);
};

export const registerUser = async (payload: RegisterPayload) => {
  const response = await api.post<TokenResponse>("/auth/signup", payload);
  return response.data;
};

export const loginUser = async (payload: LoginPayload) => {
  const response = await api.post<TokenResponse>("/auth/login", payload);
  return response.data;
};

export const initializeAuth = () => {
  const token = getStoredToken();
  if (token) {
    setAuthToken(token);
  }
  return token;
};
