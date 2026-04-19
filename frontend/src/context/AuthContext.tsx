import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { initializeAuth, loginUser, registerUser, storeToken, clearToken, LoginPayload, RegisterPayload } from "../services/auth";

interface AuthContextValue {
  token: string | null;
  authenticated: boolean;
  login: (payload: LoginPayload) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    const existingToken = initializeAuth();
    setToken(existingToken);
  }, []);

  const login = async (payload: LoginPayload) => {
    const data = await loginUser(payload);
    storeToken(data.access_token);
    setToken(data.access_token);
  };

  const register = async (payload: RegisterPayload) => {
    const data = await registerUser(payload);
    storeToken(data.access_token);
    setToken(data.access_token);
  };

  const logout = () => {
    clearToken();
    setToken(null);
  };

  const value = useMemo(
    () => ({
      token,
      authenticated: Boolean(token),
      login,
      register,
      logout,
    }),
    [token]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
};
