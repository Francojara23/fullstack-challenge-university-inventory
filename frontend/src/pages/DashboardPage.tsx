import { useState } from "react";
import { Link } from "react-router";
import { Pencil, Plus, Trash2 } from "lucide-react";
import { EmptyState, ErrorState, PageHeader } from "@/components/shared/shared";
import { Button } from "@/components/ui/button";
import { getEnrollableSessions } from "@/features/assignments/availability";
import { ChangeAssignmentDialog } from "@/features/assignments/change-assignment-dialog";
import { DeleteAssignmentDialog } from "@/features/assignments/delete-assignment-dialog";
import { useAssignments } from "@/features/assignments/hooks/useAssignments";
import { useAuth } from "@/features/auth/useAuth";
import { formatDay, formatSchedule } from "@/features/sessions/dates";
import { useSessions } from "@/features/sessions/hooks/useSessions";
import type { ClassSession } from "@/features/sessions/types";

interface AssignmentRow {
  id: string;
  session: ClassSession | undefined;
}

export function DashboardPage() {
  const { user } = useAuth();
  const assignmentsQuery = useAssignments();
  const sessionsQuery = useSessions();
  const [changing, setChanging] = useState<{ id: string; session: ClassSession } | null>(null);
  const [deleting, setDeleting] = useState<AssignmentRow | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  function renderAssignments() {
    if (assignmentsQuery.data === undefined || sessionsQuery.data === undefined) {
      if (assignmentsQuery.isError || sessionsQuery.isError) {
        return (
          <div className="p-6">
            <ErrorState
              message="No se pudieron cargar tus asignaciones."
              onRetry={() => {
                void assignmentsQuery.refetch();
                void sessionsQuery.refetch();
              }}
            />
          </div>
        );
      }
      return (
        <p role="status" className="p-8 text-center">
          Cargando asignaciones...
        </p>
      );
    }

    if (assignmentsQuery.data.length === 0) {
      return (
        <EmptyState
          title="Todavía no tenés asignaciones"
          description="Inscribite en una sesión y aparecerá acá."
        />
      );
    }

    // The API does not return sessions that ended or were removed: those go last.
    const sessions = sessionsQuery.data;
    const rows: AssignmentRow[] = assignmentsQuery.data
      .map((assignment) => ({
        id: assignment.id,
        session: sessions.find((session) => session.id === assignment.session_id),
      }))
      .sort(
        (a, b) =>
          (a.session ? Date.parse(a.session.start_datetime) : Number.MAX_SAFE_INTEGER) -
          (b.session ? Date.parse(b.session.start_datetime) : Number.MAX_SAFE_INTEGER),
      );

    return (
      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              <th>Curso</th>
              <th>Fecha</th>
              <th>Horario</th>
              <th>
                <span className="sr-only">Acciones</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ id, session }) => (
              <tr key={id}>
                {session ? (
                  <>
                    <td className="font-medium">{session.name}</td>
                    <td>{formatDay(session.start_datetime)}</td>
                    <td>{formatSchedule(session)}</td>
                  </>
                ) : (
                  <td colSpan={3} className="text-muted-foreground">
                    Sesión finalizada o no disponible
                  </td>
                )}
                <td>
                  <div className="flex justify-end gap-2">
                    {session && (
                      <Button
                        variant="outline"
                        onClick={() => {
                          setMessage(null);
                          setChanging({ id, session });
                        }}
                      >
                        <Pencil />
                        Cambiar
                      </Button>
                    )}
                    <Button
                      variant="destructive"
                      onClick={() => {
                        setMessage(null);
                        setDeleting({ id, session });
                      }}
                    >
                      <Trash2 />
                      Eliminar
                    </Button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  return (
    <>
      <PageHeader
        title={`Hola, ${user?.first_name ?? ""}`}
        description="Estas son las sesiones en las que estás inscripto."
      >
        <Button asChild size="lg">
          <Link to="/assignments">
            <Plus />
            Nueva asignación
          </Link>
        </Button>
      </PageHeader>
      {message && (
        <p role="status" className="success-note mb-6">
          {message}
        </p>
      )}
      <section className="section-frame">
        <div className="section-heading">
          <h2>Mis asignaciones</h2>
        </div>
        {renderAssignments()}
      </section>
      {changing && (
        <ChangeAssignmentDialog
          assignmentId={changing.id}
          currentSession={changing.session}
          options={getEnrollableSessions(
            sessionsQuery.data ?? [],
            assignmentsQuery.data ?? [],
            changing.id,
          )}
          onClose={() => setChanging(null)}
          onChanged={() => {
            setMessage("La asignación fue modificada.");
            setChanging(null);
          }}
        />
      )}
      {deleting && (
        <DeleteAssignmentDialog
          assignmentId={deleting.id}
          session={deleting.session}
          onClose={() => setDeleting(null)}
          onDeleted={() => {
            setMessage("La asignación fue eliminada.");
            setDeleting(null);
          }}
        />
      )}
    </>
  );
}
