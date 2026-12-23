import { Navigate, Outlet } from "react-router";

import { useAuth } from "../auth/AuthContext";

/** Show the page inside only to logged-in users. Send others to login. */
export function ProtectedRoute() {
  const { token } = useAuth();
  if (token === null) return <Navigate to="/login" replace />;
  // A new key starts the page afresh, so that switching account in another tab
  // never leaves the previous person's data on screen.
  return <Outlet key={token} />;
}
