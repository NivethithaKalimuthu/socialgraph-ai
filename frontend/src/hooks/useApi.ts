import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";

/** GET with loading/error state. Pass null to skip. Stale responses are ignored. */
export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(path !== null);
  const [version, setVersion] = useState(0);
  useEffect(() => {
    if (path === null) { setData(null); setLoading(false); return; }
    let live = true;
    setLoading(true); setError("");
    api.get<T>(path)
      .then((d) => { if (live) setData(d); })
      .catch((e: Error) => { if (live) { setData(null); setError(e.message); } })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [path, version]);
  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { data, error, loading, reload };
}
