import { createAuthenticatedHttpClient } from "@/lib/http-client";
import type { ClassSession } from "./types";

/** `GET /sessions/`: active sessions that have not ended, ordered by start date. */
export async function getSessions(
    accessToken: string,
    signal?: AbortSignal,
): Promise<ClassSession[]> {
    const client = createAuthenticatedHttpClient(accessToken);
    const response = await client.get<ClassSession[]>(
        "/sessions/",
        { signal }
    );
    return response.data;
}
