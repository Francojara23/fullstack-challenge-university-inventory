import { createAuthenticatedHttpClient } from "@/lib/http-client";
import type { Assignment, AssignmentCreate, AssignmentUpdate } from "./types";

/** `GET /assignments/`: enrollments of the authenticated student. */
export async function getAssignments(
    accessToken: string,
    signal?: AbortSignal,
): Promise<Assignment[]> {
    const client = createAuthenticatedHttpClient(accessToken);
    const response = await client.get<Assignment[]>(
        "/assignments/",
        { signal }
    );
    return response.data;
}

/** `POST /assignments/`: the student is taken from the token. */
export async function createAssignment(
    accessToken: string,
    payload: AssignmentCreate,
): Promise<Assignment> {
    const client = createAuthenticatedHttpClient(accessToken);
    const response = await client.post<Assignment>(
        "/assignments/",
        payload
    );
    return response.data;
}

/** `PATCH /assignments/{id}`: moves the enrollment to another session. */
export async function updateAssignment(
    accessToken: string,
    assignmentId: string,
    payload: AssignmentUpdate,
): Promise<Assignment> {
    const client = createAuthenticatedHttpClient(accessToken);
    const response = await client.patch<Assignment>(
        `/assignments/${assignmentId}`,
        payload
    );
    return response.data;
}

export async function deleteAssignment(
    accessToken: string,
    assignmentId: string,
): Promise<void> {
    const client = createAuthenticatedHttpClient(accessToken);
    await client.delete(`/assignments/${assignmentId}`);
}
