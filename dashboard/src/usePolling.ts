import { useEffect, useState } from "react";

interface LoadState<T> {
  data: T | null;
  error: string | null;
}

export function usePolling<T>(
  load: () => Promise<T>,
  intervalMilliseconds = 2000,
): LoadState<T> {
  const [state, setState] = useState<LoadState<T>>({ data: null, error: null });

  useEffect(() => {
    let active = true;

    const refresh = async () => {
      try {
        const data = await load();
        if (active) setState({ data, error: null });
      } catch (error) {
        if (active) {
          setState({
            data: null,
            error: error instanceof Error ? error.message : "Request failed",
          });
        }
      }
    };

    void refresh();
    const interval = window.setInterval(
      () => void refresh(),
      intervalMilliseconds,
    );
    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [intervalMilliseconds, load]);

  return state;
}
