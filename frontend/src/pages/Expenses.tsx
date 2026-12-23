import { useEffect, useState } from "react";

import { api } from "../api/client";
import { useAuth } from "../auth/AuthContext";

type User = { id: number; email: string };

export function Expenses() {
  const { logout } = useAuth();
  const [user, setUser] = useState<User | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let isCurrent = true; // false once the user has left this page
    api<User>("/auth/me")
      .then((me) => isCurrent && setUser(me))
      .catch((problem: Error) => isCurrent && setError(problem.message));
    return () => {
      isCurrent = false;
    };
  }, []);

  return (
    <>
      <header className="topbar">
        <strong>Expense Tracker</strong>
        <span className="email">{user?.email}</span>
        <button type="button" className="secondary" onClick={logout}>
          Log out
        </button>
      </header>
      <main className="page">
        <h1>Your expenses</h1>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <p>Your expenses will appear here in the next step.</p>
      </main>
    </>
  );
}
