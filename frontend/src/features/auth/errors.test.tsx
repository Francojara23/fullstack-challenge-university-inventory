import { act, renderHook } from "@testing-library/react";
import { expect, it } from "vitest";
import { getAccessToken } from "@/lib/token-storage";
import { PASSWORD, student } from "@/test/server";
import { AuthProvider } from "./AuthProvider";
import { AuthOperationCancelledError } from "./errors";
import { useAuth } from "./useAuth";

it("cancels a pending login when the student logs out", async () => {
  const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider });

  await act(async () => {
    const login = result.current.login({ email: student.email, password: PASSWORD });
    result.current.logout();
    await expect(login).rejects.toBeInstanceOf(AuthOperationCancelledError);
  });

  expect(result.current.isAuthenticated).toBe(false);
  expect(getAccessToken()).toBeNull();
});
