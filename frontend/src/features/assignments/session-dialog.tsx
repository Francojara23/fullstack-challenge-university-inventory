import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { FormField } from "@/components/shared/shared";
import type { Student } from "@/features/auth/types";
import { formatDay, formatSchedule } from "@/features/sessions/dates";
import type { ClassSession } from "@/features/sessions/types";
import { getEnrollmentErrorMessage } from "./errors";
import { useCreateAssignment } from "./hooks/useCreateAssignment";

export function SessionDialog({
  session,
  student,
  onClose,
  onAssigned,
}: {
  session: ClassSession;
  student: Student;
  onClose: () => void;
  onAssigned: () => void;
}) {
  const createAssignmentMutation = useCreateAssignment();
  const isSaving = createAssignmentMutation.isPending;

  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open && !isSaving) onClose();
      }}
    >
      <DialogContent className="session-dialog sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="session-dialog-title">
            Curso: {session.name}
          </DialogTitle>
          <DialogDescription className="sr-only">
            Datos de la sesión y asignación del estudiante.
          </DialogDescription>
        </DialogHeader>

        <dl className="session-details">
          <div>
            <dt>Fecha inicio:</dt>
            <dd>{formatDay(session.start_datetime)}</dd>
          </div>
          <div>
            <dt>Horario:</dt>
            <dd>{formatSchedule(session)}</dd>
          </div>
          <div>
            <dt>Cupo disponible:</dt>
            <dd>{session.available_capacity}</dd>
          </div>
        </dl>

        {/* The API only lets students enroll themselves, so there is a single option. */}
        <FormField label="Asignar estudiante:" name="student">
          <Select defaultValue={student.id} disabled={isSaving}>
            <SelectTrigger id="student" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent position="popper">
              <SelectItem value={student.id}>
                {student.first_name} {student.last_name}
              </SelectItem>
            </SelectContent>
          </Select>
        </FormField>

        {createAssignmentMutation.isError && (
          <p role="alert" className="form-error">
            {getEnrollmentErrorMessage(createAssignmentMutation.error)}
          </p>
        )}

        <div className="flex justify-end">
          <Button
            size="lg"
            className="px-6"
            disabled={isSaving}
            onClick={() =>
              createAssignmentMutation.mutate(
                { session_id: session.id },
                { onSuccess: onAssigned },
              )
            }
          >
            {isSaving && <Loader2 className="animate-spin" />}
            {isSaving ? "Asignando..." : "Asignar"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
