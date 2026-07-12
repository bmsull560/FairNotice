import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getCurrentUser, login, register, type User } from "@/lib/auth-api";
import { t, type Language } from "@/lib/i18n";

interface AuthFormProps {
  onAuthenticated: (user: User) => void;
  lang?: Language;
}

export function AuthForm({ onAuthenticated, lang = "en" }: AuthFormProps) {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      if (isLogin) {
        await login(email, password);
      } else {
        await register(email, password);
      }
      const user = await getCurrentUser();
      if (user) {
        onAuthenticated(user);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t(lang, "authFailed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-md mx-auto p-4 md:p-8">
      <Card>
        <CardHeader>
          <CardTitle className="text-xl font-serif">
            {isLogin ? t(lang, "signInTitle") : t(lang, "createAccountTitle")}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="auth-email">{t(lang, "emailLabel")}</Label>
              <Input
                id="auth-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="auth-password">{t(lang, "passwordLabel")}</Label>
              <Input
                id="auth-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            {error && (
              <p role="alert" className="text-sm text-urgency-red">{error}</p>
            )}

            <Button
              type="submit"
              disabled={loading}
              className="w-full bg-trust-blue hover:bg-trust-blue/90"
            >
              {loading ? t(lang, "authLoading") : isLogin ? t(lang, "signIn") : t(lang, "createAccount")}
            </Button>
          </form>

          <p className="text-sm text-slate-600 mt-4 text-center">
            {isLogin ? t(lang, "noAccount") : t(lang, "hasAccount")}{" "}
            <button
              type="button"
              onClick={() => setIsLogin((prev) => !prev)}
              className="text-trust-blue hover:underline"
            >
              {isLogin ? t(lang, "createOne") : t(lang, "signInLink")}
            </button>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
