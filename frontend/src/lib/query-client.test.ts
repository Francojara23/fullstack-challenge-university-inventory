import { QueryObserver } from "@tanstack/react-query";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { HttpError } from "./http-client";
import { createQueryClient } from "./query-client";

beforeEach(() => void vi.useFakeTimers());
afterEach(() => void vi.useRealTimers());

it.each([
  ["a server error twice", new HttpError(500, "Server error"), 3],
  ["a network failure twice", new Error("Network Error"), 3],
  ["an authorization error never", new HttpError(403, "Forbidden"), 1],
])("retries %s", async (_, error, calls) => {
  const queryFn = vi.fn().mockRejectedValue(error);
  const observer = new QueryObserver(createQueryClient(), { queryKey: ["test"], queryFn });
  const unsubscribe = observer.subscribe(() => {});

  await vi.advanceTimersByTimeAsync(60_000);

  expect(queryFn).toHaveBeenCalledTimes(calls);
  unsubscribe();
});
