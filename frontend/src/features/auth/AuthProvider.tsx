import { useState, useCallback, useMemo, useEffect, useRef } from "react";
import type { ReactNode } from "react";
import { login as loginRequest, getMe } from "./api";
import type { LoginForm } from "./schemas";
import {
  setAccessToken,
  removeAccessToken,
  getAccessToken,
} from "@/lib/token-storage";
import { AuthContext } from "./auth-context";

import type { AuthContextValue } from "./auth-context";
import { AuthOperationCancelledError } from "./errors";
import type { Student, TokenResponse } from "./types";
import { HttpError } from "@/lib/http-client";

import {
    advanceAuthGeneration,
    setActiveAuthToken,
    subscribeUnauthorized,
} from "@/lib/auth-events";

interface AuthProviderProps {
  children: ReactNode;
}

interface AuthenticatedSession {
  user: Student;
  sessionId: number;
  accessToken: string;
}

/**
 * Session provider. On mount it restores the session from the stored token; a 401 removes
 * the token (other errors keep it). Every login/logout advances the auth generation, so
 * results of superseded operations are discarded (`login` throws
 * `AuthOperationCancelledError`). `sessionId` changes on each session and is used as the
 * `key` of the query cache.
 */
export function AuthProvider({ children }: AuthProviderProps) {
  const [session, setSession] = useState<AuthenticatedSession | null>(null);
  const user: Student | null = session?.user ?? null;
  const sessionId: number | null = session?.sessionId ?? null;
  const accessToken: string | null = session?.accessToken ?? null;


  const [isInitializing, setIsInitializing] = useState<boolean>(true);

  const authVersion = useRef<number>(0);


  useEffect(() => {
      let isCancelled = false;
      const version = authVersion;

      const initializeAuth = async (): Promise<void> => {
          const currentVersion = ++authVersion.current;

          advanceAuthGeneration();

          const token = getAccessToken();

          if (token === null) {
              setIsInitializing(false);
              return;
          }

          try {
              const authenticatedUser = await getMe(token);

              if (
                  !isCancelled &&
                  currentVersion === authVersion.current
              ) {
                  setActiveAuthToken(token);

                  setSession({
                      user: authenticatedUser,
                      sessionId: currentVersion,
                      accessToken: token,
                  });
              }
          } catch (error) {
              if (
                  !isCancelled &&
                  currentVersion === authVersion.current
              ) {
                  if (
                      error instanceof HttpError &&
                      error.status === 401
                  ) {
                      removeAccessToken();
                  }

                  setSession(null);
              }
          } finally {
              if (
                  !isCancelled &&
                  currentVersion === authVersion.current
              ) {
                  setIsInitializing(false);
              }
          }
      };

      void initializeAuth();

      return () => {
          isCancelled = true;
          ++version.current;
          advanceAuthGeneration();
      };
  }, []);


  const login = useCallback(
      async (credentials: LoginForm): Promise<void> => {
          const currentVersion = ++authVersion.current;

          advanceAuthGeneration();

          setSession(null);
          removeAccessToken();
          setIsInitializing(false);

          try {
              const tokenResponse: TokenResponse =
                  await loginRequest(credentials);

              if (currentVersion !== authVersion.current) {
                  throw new AuthOperationCancelledError();
              }

              const authenticatedUser = await getMe(
                  tokenResponse.access_token
              );

              if (currentVersion !== authVersion.current) {
                  throw new AuthOperationCancelledError();
              }

              setAccessToken(tokenResponse.access_token);
              setActiveAuthToken(tokenResponse.access_token);

              setSession({
                  user: authenticatedUser,
                  sessionId: currentVersion,
                  accessToken: tokenResponse.access_token,
              });
          } catch (error) {
              if (currentVersion !== authVersion.current) {
                  throw new AuthOperationCancelledError();
              }

              removeAccessToken();
              setSession(null);

              throw error;
          }
      },
      []
  );

  const logout = useCallback((): void => {
      ++authVersion.current;

      advanceAuthGeneration();

      setIsInitializing(false);
      removeAccessToken();
      setSession(null);
  }, []);

  useEffect(() => {
    return subscribeUnauthorized(logout);
  }, [logout]);
  
  const isAuthenticated: boolean = session !== null;

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      sessionId,
      accessToken,
      isAuthenticated,
      isInitializing,
      login,
      logout,
    }),
    [user, sessionId, accessToken, isAuthenticated, isInitializing, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
