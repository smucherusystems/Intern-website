import { createContext, useContext, useState, useEffect, ReactNode } from "react";
import api from "../services/api";

interface User {
  id: number;
  email: string;
  role: string;
  is_active: boolean;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, role?: string) => Promise<void>;
  logout: () => void;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem("token"));
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (token && !user) {
      api
        .get("/api/auth/me")
        .then((res) => setUser(res.data))
        .catch(() => {
          localStorage.removeItem("token");
          setToken(null);
        })
        .finally(() => setIsLoading(false));
    } else if (!token) {
      setIsLoading(false);
    } else {
      setIsLoading(false);
    }
  }, [token, user]);

  const login = async (email: string, password: string) => {
    const res = await api.post("/api/auth/login", { email, password });
    const newToken = res.data.access_token;
    localStorage.setItem("token", newToken);
    const meRes = await api.get("/api/auth/me", {
      headers: { Authorization: `Bearer ${newToken}` },
    });
    setUser(meRes.data);
    setToken(newToken);
  };

  const register = async (email: string, password: string, role = "student") => {
    const res = await api.post("/api/auth/register", { email, password, role });
    const newToken = res.data.access_token;
    localStorage.setItem("token", newToken);
    const meRes = await api.get("/api/auth/me", {
      headers: { Authorization: `Bearer ${newToken}` },
    });
    setUser(meRes.data);
    setToken(newToken);
  };

  const logout = () => {
    localStorage.removeItem("token");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, login, register, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
