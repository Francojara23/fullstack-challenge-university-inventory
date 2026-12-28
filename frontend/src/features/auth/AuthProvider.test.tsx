import { act, renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { getAccessToken, setAccessToken } from "@/lib/token-storage";
import { PASSWORD, server, student, TOKEN } from "@/test/server";
import { AuthProvider } from "./AuthProvider";
import { AuthOperationCancelledError } from "./errors";
import { useAuth } from "./useAuth";

const renderAuth = () => renderHook(() => useAuth(), { wrapper: AuthProvider });

/** Hold `GET /auth/me` until `respond` is called. */
function holdMe(status: number) {
  let respond = () => {};
  const released = new Promise<void>((resolve) => {
    respond = resolve;
  });
  const requested = vi.fn();
  server.use(
    http.get("/api/auth/me", async () => {
      requested();
      await released;
      return HttpResponse.json(student, { status });
    }),
  );
  return { requested, respond };
}

describe("AuthProvider", () => {
  it.each([
    [401, null],
    [500, TOKEN],
  ])("after a %i while restoring the session, the stored token is %s", async (status, token) => {
    server.use(http.get("/api/auth/me", () => new HttpResponse(null, { status })));
    setAccessToken(TOKEN);
    const { result } = renderAuth();

    await waitFor(() => expect(result.current.isInitializing).toBe(false));
    expect(result.current.isAuthenticated).toBe(false);
    expect(getAccessToken()).toBe(token);
  });

  it.each([200, 401])("ignores a late %i of a restore after logging out", async (status) => {
    const me = holdMe(status);
    setAccessToken(TOKEN);
    const { result } = renderAuth();
    await waitFor(() => expect(me.requested).toHaveBeenCalled());

    act(() => result.current.logout());
    await act(async () => {
      me.respond();
      await new Promise((resolve) => setTimeout(resolve, 50));
    });

    expect(result.current.isAuthenticated).toBe(false);
  });

  it("cancels a login if the student logs out while loading the profile", async () => {
    const me = holdMe(200);
    const { result } = renderAuth();

    await act(async () => {
      const login = result.current.login({ email: student.email, password: PASSWORD });
      await vi.waitFor(() => expect(me.requested).toHaveBeenCalled());
      result.current.logout();
      me.respond();
      await expect(login).rejects.toBeInstanceOf(AuthOperationCancelledError);
    });

    expect(getAccessToken()).toBeNull();
  });
});

it("useAuth cannot be used outside AuthProvider", () => {
  vi.spyOn(console, "error").mockImplementation(() => {});

  expect(() => renderHook(() => useAuth())).toThrow("useAuth must be used within AuthProvider");
  vi.restoreAllMocks();
});
