import { useCallback, useEffect, useRef, useState } from "react";
import { api, changed } from "../services/api";

/** GET a resource; keeps the old data on screen while refreshing. Pass null to skip. */
export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(path !== null);
  const latest = useRef(0);

  const reload = useCallback(async () => {
    if (path === null) return;
    const ticket = ++latest.current;
    try {
      const result = await api.get<T>(path);
      if (ticket === latest.current) {
        setData(result);
        setError("");
      }
    } catch (e) {
      if (ticket === latest.current) setError((e as Error).message);
    } finally {
      if (ticket === latest.current) setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    setLoading(path !== null);
    void reload();
    changed.addEventListener("change", reload);
    return () => changed.removeEventListener("change", reload);
  }, [reload, path]);

  return { data, error, loading, reload };
}
