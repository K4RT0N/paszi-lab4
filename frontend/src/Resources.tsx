import { useEffect, useState, type FormEvent } from "react";

async function api<T>(path: string, method = "GET", data?: object): Promise<T> {
  const response = await fetch("/api" + path, {
    method,
    headers: data ? { "Content-Type": "application/json" } : undefined,
    body: data ? JSON.stringify(data) : undefined,
  });
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) {
    throw new Error(result?.detail || "Сервер недоступен");
  }
  return result;
}

export default function Resources() {
  const [login, setLogin] = useState("");
  const [resourceId, setResourceId] = useState("");
  const [content, setContent] = useState("");
  const [opened, setOpened] = useState<string | null>(null);
  const [pending, setPending] = useState(true);
  const [result, setResult] = useState<{ ok: boolean; message: string } | null>(null);

  useEffect(() => {
    api<{ login: string }>("/session")
      .then(data => setLogin(data.login))
      .catch(() => {})
      .finally(() => setPending(false));
  }, []);

  async function run(action: () => Promise<string>) {
    setPending(true);
    setResult(null);
    setOpened(null);
    try {
      setResult({ ok: true, message: await action() });
    } catch (error) {
      setResult({ ok: false, message: error instanceof Error ? error.message : "Ошибка запроса" });
    } finally {
      setPending(false);
    }
  }

  function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    void run(async () => {
      const data = await api<{ login: string }>("/login", "POST", {
        login: fields.get("login"),
        password: fields.get("password"),
      });
      setLogin(data.login);
      return "Вход выполнен";
    });
  }

  function signOut() {
    void run(async () => {
      await api("/logout", "POST");
      setLogin("");
      setResourceId("");
      setContent("");
      return "Вы вышли";
    });
  }

  function createResource() {
    void run(async () => {
      const data = await api<{ id: number }>("/resources", "POST", { content });
      setResourceId(String(data.id));
      return "Ресурс создан. Номер " + data.id;
    });
  }

  function openResource() {
    void run(async () => {
      const data = await api<{ content: string }>("/resources/" + resourceId);
      setOpened(data.content);
      return "Доступ разрешён";
    });
  }

  function changeResource(method: "PUT" | "DELETE") {
    void run(async () => {
      const data = await api<{ message: string }>(
        "/resources/" + resourceId,
        method,
        method === "PUT" ? { content } : undefined,
      );
      return data.message;
    });
  }

  function savePermissions(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    void run(async () => {
      const data = await api<{ message: string }>("/resources/" + resourceId + "/permissions", "PUT", {
        login: fields.get("recipient"),
        can_read: fields.has("read"),
        can_update: fields.has("update"),
        can_delete: fields.has("delete"),
      });
      return data.message;
    });
  }

  return (
    <main>
      <h1>Ресурсы</h1>
      <p><a href="/register">Регистрация</a></p>
      {login ? (
        <>
          <p>Пользователь: <b>{login}</b></p>
          <button type="button" disabled={pending} onClick={signOut}>Выйти</button>

          <h2>Работа с ресурсом</h2>
          <form onSubmit={event => event.preventDefault()}>
            <label htmlFor="resource-id">Номер ресурса</label>
            <input id="resource-id" type="number" min={1} value={resourceId}
              onChange={event => { setResourceId(event.target.value); setOpened(null); }} />
            <label htmlFor="content">Текст для создания или изменения</label>
            <textarea id="content" rows={3} maxLength={2000} value={content}
              onChange={event => setContent(event.target.value)} />
            <div className="actions">
              <button type="button" disabled={pending || !content.trim()} onClick={createResource}>Создать</button>
              <button type="button" disabled={pending || !resourceId} onClick={openResource}>Прочитать</button>
              <button type="button" disabled={pending || !resourceId || !content.trim()}
                onClick={() => changeResource("PUT")}>Изменить</button>
              <button type="button" disabled={pending || !resourceId}
                onClick={() => changeResource("DELETE")}>Удалить</button>
            </div>
          </form>

          <h2>Выдать права</h2>
          <form onSubmit={savePermissions}>
            <label htmlFor="recipient">Логин получателя</label>
            <input id="recipient" name="recipient" required minLength={3} maxLength={32} />
            <div className="actions">
              <label><input type="checkbox" name="read" /> Чтение</label>
              <label><input type="checkbox" name="update" /> Изменение</label>
              <label><input type="checkbox" name="delete" /> Удаление</label>
            </div>
            <button type="submit" disabled={pending || !resourceId}>Сохранить права</button>
          </form>
        </>
      ) : (
        <form onSubmit={signIn}>
          <label htmlFor="login">Логин</label>
          <input id="login" name="login" autoComplete="username" required />
          <label htmlFor="password">Пароль</label>
          <input id="password" name="password" type="password" autoComplete="current-password" required />
          <button type="submit" disabled={pending}>Войти</button>
        </form>
      )}
      {result && <p role={result.ok ? "status" : "alert"}>{result.message}</p>}
      {opened !== null && <p className="resource-text">{opened}</p>}
    </main>
  );
}
