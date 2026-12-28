import { QueryClient } from "@tanstack/react-query";
import { HttpError } from "./http-client";

/**
 * Create the `QueryClient` of a session. Queries retry up to twice, except on 401/403.
 * Mutations are never retried.
 */
export function createQueryClient(): QueryClient {
    return new QueryClient({
        defaultOptions: {
            queries: {
                retry: (failureCount, error) => {
                    if (
                        error instanceof HttpError &&
                        (
                            error.status === 401 ||
                            error.status === 403
                        )
                    ) {
                        return false;
                    }

                    return failureCount < 2;
                },
            },
            mutations: {
                retry: false,
            },
        },
    });
}
