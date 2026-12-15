import { useCallback, useEffect, useState } from "react";

interface PollState<T> {
  data: T | null;
  error: string | null;
}

interface LoadState<T> extends PollState<T> {
  refresh: () => Promise<void>;
}

export function usePolling<T>(
  load: () => Promise<T>,
  intervalMilliseconds = 2000,
): LoadState<T> {
  const [state, setState] = useState<PollState<T>>({ data: null, error: null });

  const refresh = useCallback(async () => {
    try {
      const data = await load();
      setState({ data, error: null });
    } catch (error) {
      setState({
        data: null,
        error: error instanceof Error ? error.message : "Request failed",
      });
    }
  }, [load]);

  useEffect(() => {
    void refresh();
    const interval = window.setInterval(
      () => void refresh(),
      intervalMilliseconds,
    );
    return () => {
      window.clearInterval(interval);
    };
  }, [intervalMilliseconds, load, refresh]);

  return { ...state, refresh };
}
