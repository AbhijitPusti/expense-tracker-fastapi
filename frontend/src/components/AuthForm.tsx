import { useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Navigate } from "react-router";

import { useAuth } from "../auth/AuthContext";
import { SlowNotice } from "./SlowNotice";

type Props = {
  title: string;
  isNewPassword?: boolean;
  onSubmit: (email: string, password: string) => Promise<void>;
  children: ReactNode; // the link shown below the form
};

/** The email and password form shared by the login and signup pages. */
export function AuthForm({ title, isNewPassword = false, onSubmit, children }: Props) {
  const { isLoggedIn } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSending, setIsSending] = useState(false);

  // Also what moves the user on after a successful login or signup.
  if (isLoggedIn) return <Navigate to="/expenses" replace />;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault(); // stop the browser from reloading the page
    setError("");
    setIsSending(true);
    try {
      await onSubmit(email, password);
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Something went wrong.");
    } finally {
      setIsSending(false);
    }
  }

  return (
    <div className="auth-page">
      <p className="brand">
        <span className="brand-mark" aria-hidden="true">
          ₹
        </span>
        Expense Tracker
      </p>
      <main className="card">
        <h1>{title}</h1>
        <form onSubmit={handleSubmit}>
          <label>
            Email
            <input
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete={isNewPassword ? "new-password" : "current-password"}
              required
              minLength={isNewPassword ? 8 : undefined}
              maxLength={128}
              aria-describedby={isNewPassword ? "password-hint" : undefined}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          {isNewPassword && (
            <p id="password-hint" className="hint">
              At least 8 characters
            </p>
          )}
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          <button type="submit" disabled={isSending}>
            {isSending ? "Please wait…" : title}
          </button>
          {isSending && <SlowNotice />}
        </form>
        <p>{children}</p>
      </main>
    </div>
  );
}
