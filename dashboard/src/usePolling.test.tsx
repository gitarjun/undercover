import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { usePolling } from "./usePolling";

function PollingView({ load }: Readonly<{ load: () => Promise<string> }>) {
  const { data } = usePolling(load);
  return <p>{data ?? "Loading"}</p>;
}

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

it("refreshes data every two seconds", async () => {
  vi.useFakeTimers();
  const load = vi
    .fn<() => Promise<string>>()
    .mockResolvedValueOnce("First")
    .mockResolvedValue("Second");
  render(<PollingView load={load} />);

  await act(async () => Promise.resolve());
  expect(screen.getByText("First")).toBeDefined();

  await act(async () => vi.advanceTimersByTimeAsync(2000));
  expect(screen.getByText("Second")).toBeDefined();
  expect(load).toHaveBeenCalledTimes(2);
});
