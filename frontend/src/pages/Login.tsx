import { useState, type FormEvent } from "react";
import { LuShieldCheck } from "react-icons/lu";
import { ErrorBox } from "../components/ui";
import { api } from "../services/api";
import type { User } from "../types";

export function Login({ onLogin }: { onLogin: (token: string, user: User) => void }) {
  const [register, setRegister] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true); setError("");
    try {
      const r = await api.send<{ token: string; user: User }>("POST", register ? "/auth/register" : "/auth/login", body);
      onLogin(r.token, r.user);
    } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <form onSubmit={submit} className="card w-full max-w-sm space-y-4">
        <div className="text-center"><LuShieldCheck size={40} className="mx-auto text-aqua drop-shadow-[0_0_12px_#22d3ee]" />
          <h1 className="mt-2 text-2xl font-bold text-white">SocialGraph AI</h1><p className="text-sm text-slate-400">Coordinated threat intelligence</p></div>
        {register && <label className="block"><span className="label">Name</span><input className="input" name="name" required /></label>}
        <label className="block"><span className="label">Email</span><input className="input" name="email" type="email" required /></label>
        <label className="block"><span className="label">Password</span><input className="input" name="password" type="password" minLength={register ? 10 : 1} required /></label>
        {error && <ErrorBox message={error} />}
        <button className="btn w-full" disabled={busy}>{busy ? "Please wait…" : register ? "Create account" : "Sign in"}</button>
        <button type="button" className="w-full cursor-pointer text-sm text-aqua hover:underline" onClick={() => setRegister(!register)}>{register ? "I already have an account" : "Create a new account"}</button>
      </form>
    </div>
  );
}
