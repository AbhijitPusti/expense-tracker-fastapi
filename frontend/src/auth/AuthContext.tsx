import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";

import { api, setSessionEndedHandler } from "../api/client";
import { clearToken, getToken, saveToken } from "./token";

type Auth = {
  isLoggedIn: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  // Having a token only decides what we show. The backend checks if it's valid.
  const [isLoggedIn, setIsLoggedIn] = useState(() => getToken() !== null);

  useEffect(() => {
    setSessionEndedHandler(() => setIsLoggedIn(false));
    return () => setSessionEndedHandler(() => {});
  }, []);

  async function login(email: string, password: string) {
    const reply = await api<{ access_token: string }>("/auth/login", {
      method: "POST",
      body: { email, password },
    });
    saveToken(reply.access_token);
    setIsLoggedIn(true);
  }

  async function signup(email: string, password: string) {
    await api("/auth/signup", { method: "POST", body: { email, password } });
    await login(email, password);
  }

  function logout() {
    clearToken();
    setIsLoggedIn(false);
  }

  return (
    <AuthContext value={{ isLoggedIn, login, signup, logout }}>
      {children}
    </AuthContext>
  );
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used inside AuthProvider");
  return auth;
}
