import { Link } from "react-router";

import { useAuth } from "../auth/AuthContext";
import { AuthForm } from "../components/AuthForm";

export function Signup() {
  const { signup } = useAuth();
  return (
    <AuthForm title="Sign up" isNewPassword onSubmit={signup}>
      Already have an account? <Link to="/login">Log in</Link>
    </AuthForm>
  );
}
