import { useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import Resources from "./Resources";
import "./style.css";

function RegistrationForm() {
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; message: string } | null>(null);

  async function register(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);

    setPending(true);
    setResult(null);
    try {
      const response = await fetch("/api/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          login: fields.get("login"),
          password: fields.get("password"),
        }),
      });
      const data = await response.json();
      setResult({
        ok: response.ok,
        message: response.ok ? data.message : data.detail || "Ошибка регистрации",
      });
      if (response.ok) form.reset();
    } catch {
      setResult({ ok: false, message: "Сервер недоступен. Попробуйте ещё раз." });
    } finally {
      setPending(false);
    }
  }

  return (
    <main>
      <h1>Регистрация</h1>
      <p><a href="/resources">Войти и открыть ресурсы</a></p>
      <form onSubmit={register}>
        <label htmlFor="login">Логин</label>
        <input id="login" name="login" autoComplete="username" required
          minLength={3} maxLength={32} aria-describedby="login-help" />
        <small id="login-help">3–32 символа. Латинские буквы, цифры и . _ -</small>

        <label htmlFor="password">Пароль</label>
        <input id="password" name="password" type="password" autoComplete="new-password"
          required minLength={8} maxLength={256} aria-describedby="password-help" />
        <small id="password-help">От 8 символов: заглавная и строчная буквы, цифра и спецсимвол.</small>

        <button type="submit" disabled={pending}>
          {pending ? "Подождите…" : "Зарегистрироваться"}
        </button>
        {result && <p role={result.ok ? "status" : "alert"}>{result.message}</p>}
      </form>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  location.pathname === "/resources" ? <Resources /> : <RegistrationForm />,
);
