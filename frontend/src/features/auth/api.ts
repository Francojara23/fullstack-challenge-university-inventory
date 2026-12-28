import { createAuthenticatedHttpClient, httpClient } from "@/lib/http-client";
import type { LoginForm } from "./schemas";
import type { Student, StudentRegister, TokenResponse } from "./types";

/** `POST /auth/login`: generic 401 for invalid credentials. */
export async function login(
    credentials: LoginForm
): Promise<TokenResponse> {
    const response = await httpClient.post<TokenResponse>(
        "/auth/login",
        credentials
    );
    return response.data;
}

/** `POST /auth/register`: it does not log in; 409 if the email is already registered. */
export async function register(
    payload: StudentRegister
): Promise<Student> {
    const response = await httpClient.post<Student>(
        "/auth/register",
        payload
    );
    return response.data;
}

/** `GET /auth/me`: a 401 here is handled by the caller (AuthProvider). */
export async function getMe(token: string): Promise<Student> {
    const client = createAuthenticatedHttpClient(
        token,
        false
    );

    const response = await client.get<Student>("/auth/me");

    return response.data;
}
