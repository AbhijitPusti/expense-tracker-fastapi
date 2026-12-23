import { Navigate, Route, Routes } from "react-router";

import { ProtectedRoute } from "./components/ProtectedRoute";
import { Expenses } from "./pages/Expenses";
import { Login } from "./pages/Login";
import { Signup } from "./pages/Signup";

/** Which page to show for each address. */
export function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/expenses" element={<Expenses />} />
      </Route>
      <Route path="*" element={<Navigate to="/expenses" replace />} />
    </Routes>
  );
}
