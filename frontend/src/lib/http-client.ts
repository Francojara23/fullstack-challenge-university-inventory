import axios, { type AxiosError, type AxiosInstance} from "axios"
import {
    getAuthGeneration,
    notifyUnauthorized,
} from "./auth-events";

/**
 * Normalized error for unsuccessful HTTP responses. `detail` is the `detail` field of the
 * body (string, list of 422 validation errors, etc.) or `null` if missing.
 */
export class HttpError extends Error {
    readonly status: number;
    readonly detail: unknown;

    constructor(
        status: number,
        message: string,
        detail: unknown = null,
    ) {
        super(message);

        this.name = "HttpError";
        this.status = status;
        this.detail = detail;
    }
}

/**
 * Turn an axios error with a response into `HttpError`. Without a response (network,
 * timeout) the original error is returned.
 */
function normalizeHttpError(error: AxiosError<unknown>): Error {
    const response = error.response

    if (response === undefined) {
        return error;
    }

    const body: unknown = response.data;

    let message = `HTTP error ${response.status}`;
    let detail: unknown = null;

    if (
        typeof body === "object" &&
        body !== null &&
        "detail" in body
    ) {
        detail = body.detail;

        if (typeof detail === "string") {
            message = detail;
        }
    }
    return new HttpError(
        response.status,
        message,
        detail
    );
};

/** Base axios client. `VITE_API_BASE_URL` sets the API address (`/api` by default). */
function createBaseHttpClient(): AxiosInstance {
    const client = axios.create({
        baseURL: import.meta.env.VITE_API_BASE_URL ?? "/api",
        timeout: 10000,
        allowAbsoluteUrls: false,
        headers:{
            Accept: "application/json"
        }
    });
    client.interceptors.response.use(
        (response) => response,
        
        (error: unknown) => {
            if (axios.isAxiosError<unknown>(error)) {
                throw normalizeHttpError(error);
            }
            throw error;
            
        }
    );
    return client;
}

/**
 * Create a client with `Authorization: Bearer <token>`. A 401 closes the session through
 * `notifyUnauthorized`, unless `handleUnauthorized` is `false`.
 */
export function createAuthenticatedHttpClient(
    token: string,
    handleUnauthorized: boolean = true
): AxiosInstance {
    const client = createBaseHttpClient();
    const generation = getAuthGeneration();

    client.defaults.headers.common["Authorization"] =
        `Bearer ${token}`;

    if (handleUnauthorized) {
        client.interceptors.response.use(
            (response) => response,
            (error: unknown) => {
                if (
                    error instanceof HttpError &&
                    error.status === 401
                ) {
                    notifyUnauthorized(generation, token);
                }

                throw error;
            }
        );
    }

    return client;
}

/** Client without authentication (login, register); it never closes the session. */
export const httpClient: AxiosInstance = createBaseHttpClient();
