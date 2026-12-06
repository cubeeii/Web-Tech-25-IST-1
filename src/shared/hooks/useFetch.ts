import { useCallback, useEffect, useState } from 'react';

export type FetchState<T> = { data: T | null; loading: boolean; error: Error | null; reload: () => void };

export function useFetch<T>(request: (signal: AbortSignal) => Promise<T>): FetchState<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((value) => value + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    request(controller.signal).then((result) => {
      if (!controller.signal.aborted) setData(result);
    }).catch((caught: unknown) => {
      if (!controller.signal.aborted) setError(caught instanceof Error ? caught : new Error('Не удалось загрузить данные.'));
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [request, version]);

  return { data, loading, error, reload };
}
