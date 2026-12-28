import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import type { Assignment } from "@/features/assignments/types";
import type { Student } from "@/features/auth/types";
import type { ClassSession } from "@/features/sessions/types";

export const TOKEN = "valid-token";
export const PASSWORD = "password123";

export const student: Student = {
    id: "student-1",
    first_name: "Ana",
    last_name: "Prueba",
    email: "ana@example.com",
    is_active: true,
    role: "STUDENT",
};

export function buildSession(
    name: string,
    start: string,
    end: string,
    available_capacity = 10,
): ClassSession {
    return {
        id: name,
        name,
        start_datetime: `${start}:00-03:00`,
        end_datetime: `${end}:00-03:00`,
        capacity: 10,
        available_capacity,
        is_active: true,
    };
}

export function buildAssignment(sessionId: string): Assignment {
    return {
        id: `assignment-${sessionId}`,
        student_id: student.id,
        session_id: sessionId,
        created_at: "2027-01-01T00:00:00Z",
        updated_at: "2027-01-01T00:00:00Z",
    };
}

/** State of the fake API; each test sets the enrollments it needs. */
export const api: { sessions: ClassSession[]; assignments: Assignment[] } = {
    sessions: [],
    assignments: [],
};

export function resetApi(): void {
    api.sessions = [
        buildSession("Fisica", "2027-01-05T08:00", "2027-01-05T10:00"),
        buildSession("Quimica", "2027-01-06T09:00", "2027-01-06T11:00"),
    ];
    api.assignments = [];
}

resetApi();

export const server = setupServer(
    http.post("/api/auth/register", () => HttpResponse.json(student, { status: 201 })),
    http.post("/api/auth/login", async ({ request }) => {
        const { password } = (await request.json()) as { password: string };
        return password === PASSWORD
            ? HttpResponse.json({ access_token: TOKEN })
            : HttpResponse.json({ detail: "Incorrect credentials" }, { status: 401 });
    }),
    http.get("/api/auth/me", ({ request }) =>
        request.headers.get("Authorization") === `Bearer ${TOKEN}`
            ? HttpResponse.json(student)
            : HttpResponse.json({ detail: "Could not validate authentication" }, { status: 401 }),
    ),
    http.get("/api/sessions/", () => HttpResponse.json(api.sessions)),
    http.get("/api/assignments/", () => HttpResponse.json(api.assignments)),
    http.post("/api/assignments/", async ({ request }) => {
        const { session_id } = (await request.json()) as { session_id: string };
        const assignment = buildAssignment(session_id);
        api.assignments.push(assignment);
        return HttpResponse.json(assignment, { status: 201 });
    }),
    http.patch("/api/assignments/:id", async ({ params, request }) => {
        const { session_id } = (await request.json()) as { session_id: string };
        api.assignments = api.assignments.map((assignment) =>
            assignment.id === params.id ? { ...assignment, session_id } : assignment,
        );
        return HttpResponse.json(api.assignments[0]);
    }),
    http.delete("/api/assignments/:id", ({ params }) => {
        api.assignments = api.assignments.filter(({ id }) => id !== params.id);
        return new HttpResponse(null, { status: 204 });
    }),
);
