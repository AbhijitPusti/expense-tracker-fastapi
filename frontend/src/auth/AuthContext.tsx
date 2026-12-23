import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";

import { api, setSessionEndedHandler } from "../api/client";
import { clearToken, getToken, saveToken } from "./token";

type Auth = {
  token: string | null;
  isLoggedIn: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  // Having a token only decides what we show. The backend checks if it's valid.
  const [token, setToken] = useState(getToken);

  useEffect(() => {
    const readTokenAgain = () => setToken(getToken());
    setSessionEndedHandler(readTokenAgain);
    // The browser sends "storage" when another tab changes localStorage, so
    // logging out or switching account in one tab updates all of them.
    window.addEventListener("storage", readTokenAgain);
    return () => {
      setSessionEndedHandler(() => {});
      window.removeEventListener("storage", readTokenAgain);
    };
  }, []);

  async function login(email: string, password: string) {
    const reply = await api<{ access_token: string }>("/auth/login", {
      method: "POST",
      body: { email, password },
    });
    saveToken(reply.access_token);
    setToken(reply.access_token);
  }

  async function signup(email: string, password: string) {
    await api("/auth/signup", { method: "POST", body: { email, password } });
    await login(email, password);
  }

  function logout() {
    clearToken();
    setToken(null);
  }

  return (
    <AuthContext
      value={{ token, isLoggedIn: token !== null, login, signup, logout }}
    >
      {children}
    </AuthContext>
  );
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used inside AuthProvider");
  return auth;
}
