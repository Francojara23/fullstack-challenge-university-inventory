import type { ReactNode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook } from "@testing-library/react";
import { expect, it } from "vitest";
import { AuthProvider } from "@/features/auth/AuthProvider";
import { useSessions } from "@/features/sessions/hooks/useSessions";
import { createQueryClient } from "@/lib/query-client";
import { useAssignments } from "./useAssignments";
import { useCreateAssignment } from "./useCreateAssignment";
import { useDeleteAssignment } from "./useDeleteAssignment";
import { useUpdateAssignment } from "./useUpdateAssignment";

const MESSAGE = "The operation requires an authenticated session";

function wrapper({ children }: { children: ReactNode }) {
  const client = createQueryClient();
  client.setDefaultOptions({ queries: { retry: false } });
  return (
    <AuthProvider>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </AuthProvider>
  );
}

it.each([
  ["useSessions", useSessions],
  ["useAssignments", useAssignments],
])("%s does not request data without a session", async (_, useHook) => {
  const { result } = renderHook(() => useHook(), { wrapper });
  expect(result.current.fetchStatus).toBe("idle");

  await act(async () => {
    expect((await result.current.refetch()).error).toEqual(new Error(MESSAGE));
  });
});

it("rejects every change without a session", async () => {
  const { result } = renderHook(
    () => ({
      create: useCreateAssignment(),
      update: useUpdateAssignment(),
      remove: useDeleteAssignment(),
    }),
    { wrapper },
  );
  const payload = { session_id: "Fisica" };

  await act(async () => {
    await expect(result.current.create.mutateAsync(payload)).rejects.toThrow(MESSAGE);
    await expect(
      result.current.update.mutateAsync({ assignmentId: "1", payload }),
    ).rejects.toThrow(MESSAGE);
    await expect(result.current.remove.mutateAsync("1")).rejects.toThrow(MESSAGE);
  });
});
