import AuthGate from "@/components/Auth/AuthGate";

export const metadata = {
  title: "Login | Presenton",
  description: "Sign in to Presenton",
};

export default function LoginPage() {
  return <AuthGate />;
}
