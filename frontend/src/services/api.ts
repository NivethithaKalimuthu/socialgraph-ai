const TOKEN = "sg_token";

export const getToken = () => { try { return localStorage.getItem(TOKEN) ?? ""; } catch { return ""; } };
export const setToken = (t: string) => { try { t ? localStorage.setItem(TOKEN, t) : localStorage.removeItem(TOKEN); } catch { /* storage unavailable */ } };

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) { super(message); this.status = status; }
}

export function query(params: Record<string, string | number | boolean | undefined>) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "" && v !== false) q.set(k, String(v));
  return q.size ? `?${q}` : "";
}

async function request(path: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  if (getToken()) headers.set("Authorization", `Bearer ${getToken()}`);
  const res = await fetch(`/api${path}`, { ...init, headers });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    if (res.status === 401 && getToken()) { setToken(""); window.location.assign("/"); }
    throw new ApiError(res.status, body.detail ?? `Request failed (${res.status})`);
  }
  return res;
}

export const api = {
  get: <T>(path: string) => request(path).then((r) => r.json() as Promise<T>),
  send: <T>(method: string, path: string, body?: unknown) =>
    request(path, { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) })
      .then((r) => r.json() as Promise<T>),
  upload: <T>(file: File) => request(`/datasets${query({ name: file.name })}`, { method: "POST", body: file }).then((r) => r.json() as Promise<T>),
  async download(path: string) {
    const res = await request(path);
    const name = /filename="(.+?)"/.exec(res.headers.get("Content-Disposition") ?? "")?.[1] ?? "report";
    const url = URL.createObjectURL(await res.blob());
    const a = Object.assign(document.createElement("a"), { href: url, download: name });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};
