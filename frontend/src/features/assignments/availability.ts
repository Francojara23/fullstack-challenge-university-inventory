import type { ClassSession } from "@/features/sessions/types";
import type { Assignment } from "./types";

function overlaps(a: ClassSession, b: ClassSession): boolean {
    return (
        new Date(a.start_datetime) < new Date(b.end_datetime) &&
        new Date(a.end_datetime) > new Date(b.start_datetime)
    );
}

/**
 * Sessions the student can enroll in: with capacity, not enrolled yet and without schedule
 * conflicts. This is only for display; the backend enforces the rules.
 * When changing an enrollment, its own schedule (`changedAssignmentId`) is not a conflict.
 */
export function getEnrollableSessions(
    sessions: ClassSession[],
    assignments: Assignment[],
    changedAssignmentId?: string,
): ClassSession[] {
    const enrolledIds = new Set(assignments.map((assignment) => assignment.session_id));
    const busyIds = new Set(
        assignments
            .filter((assignment) => assignment.id !== changedAssignmentId)
            .map((assignment) => assignment.session_id),
    );
    const busySessions = sessions.filter((session) => busyIds.has(session.id));

    return sessions.filter(
        (session) =>
            session.available_capacity > 0 &&
            !enrolledIds.has(session.id) &&
            !busySessions.some((other) => overlaps(session, other)),
    );
}
