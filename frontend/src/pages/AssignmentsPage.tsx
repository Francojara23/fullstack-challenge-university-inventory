import { useState } from "react";
import { EmptyState, ErrorState, PageHeader } from "@/components/shared/shared";
import { getEnrollableSessions } from "@/features/assignments/availability";
import { useAssignments } from "@/features/assignments/hooks/useAssignments";
import { SessionDialog } from "@/features/assignments/session-dialog";
import { useAuth } from "@/features/auth/useAuth";
import { formatSchedule, getDayParts, groupByDay } from "@/features/sessions/dates";
import { useSessions } from "@/features/sessions/hooks/useSessions";
import type { ClassSession } from "@/features/sessions/types";

export function AssignmentsPage() {
  const { user } = useAuth();
  const sessionsQuery = useSessions();
  const assignmentsQuery = useAssignments();
  const [selectedDay, setSelectedDay] = useState<string | null>(null);
  const [selectedSession, setSelectedSession] = useState<ClassSession | null>(null);
  const [assignedCourse, setAssignedCourse] = useState<string | null>(null);

  function renderCalendar() {
    if (sessionsQuery.data === undefined || assignmentsQuery.data === undefined) {
      if (sessionsQuery.isError || assignmentsQuery.isError) {
        return (
          <ErrorState
            message="No se pudieron cargar las sesiones."
            onRetry={() => {
              void sessionsQuery.refetch();
              void assignmentsQuery.refetch();
            }}
          />
        );
      }
      return <p role="status">Cargando sesiones...</p>;
    }

    const days = groupByDay(
      getEnrollableSessions(sessionsQuery.data, assignmentsQuery.data),
    );
    // The selected day disappears once it has no more sessions to enroll in.
    const activeDay =
      selectedDay !== null && days.has(selectedDay)
        ? selectedDay
        : days.keys().next().value;

    if (activeDay === undefined) {
      return (
        <EmptyState
          title="No hay sesiones disponibles"
          description="Por el momento no hay sesiones a las que puedas inscribirte."
        />
      );
    }

    return (
      <>
        <section className="calendar-section">
          <h2>Calendario:</h2>
          <div className="tile-grid">
            {[...days].map(([key, [firstSession]]) => {
              const { weekday, day, month } = getDayParts(firstSession.start_datetime);
              return (
                <button
                  key={key}
                  type="button"
                  className="tile"
                  aria-pressed={key === activeDay}
                  onClick={() => setSelectedDay(key)}
                >
                  <span>{weekday}</span>
                  <span>{day}</span>
                  <span>{month}</span>
                </button>
              );
            })}
          </div>
        </section>

        <section className="calendar-section">
          <h2>Sesiones disponibles:</h2>
          <div className="tile-grid">
            {days.get(activeDay)?.map((session) => (
              <button
                key={session.id}
                type="button"
                className="tile"
                aria-haspopup="dialog"
                data-selected={session.id === selectedSession?.id}
                onClick={() => {
                  setAssignedCourse(null);
                  setSelectedSession(session);
                }}
              >
                <span>{session.name}</span>
                <span>{formatSchedule(session)}</span>
                <span>Cupo: {session.available_capacity}</span>
              </button>
            ))}
          </div>
        </section>
      </>
    );
  }

  return (
    <>
      <PageHeader
        title="Asignaciones"
        description="Elegí una fecha y la sesión en la que querés inscribirte."
      />
      {assignedCourse && (
        <p role="status" className="success-note mb-6">
          Te inscribiste en {assignedCourse}.
        </p>
      )}
      {renderCalendar()}
      {selectedSession && user && (
        <SessionDialog
          session={selectedSession}
          student={user}
          onClose={() => setSelectedSession(null)}
          onAssigned={() => {
            setAssignedCourse(selectedSession.name);
            setSelectedSession(null);
          }}
        />
      )}
    </>
  );
}
