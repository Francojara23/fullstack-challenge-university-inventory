import { createContext } from "react";
import type { LoginForm } from "./schemas";
import type { Student } from "./types";

export interface AuthContextValue {
    user: Student | null;
    sessionId: number | null;
    accessToken: string | null;
    isAuthenticated: boolean;
    isInitializing: boolean;
    login: (credentials: LoginForm) => Promise<void>;
    logout: () => void;
}


export const AuthContext =
    createContext<AuthContextValue | undefined>(
        undefined
    );
