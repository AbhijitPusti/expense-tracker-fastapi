import { Link } from "react-router";

import { useAuth } from "../auth/AuthContext";
import { AuthForm } from "../components/AuthForm";

export function Login() {
  const { login } = useAuth();
  return (
    <AuthForm title="Log in" onSubmit={login}>
      New here? <Link to="/signup">Create an account</Link>
    </AuthForm>
  );
}
