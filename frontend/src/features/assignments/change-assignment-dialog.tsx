import { useState } from "react";
import { Loader2 } from "lucide-react";
import { FormField } from "@/components/shared/shared";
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
import { formatDay, formatSchedule } from "@/features/sessions/dates";
import type { ClassSession } from "@/features/sessions/types";
import { getEnrollmentErrorMessage } from "./errors";
import { useUpdateAssignment } from "./hooks/useUpdateAssignment";

export function ChangeAssignmentDialog({
  assignmentId,
  currentSession,
  options,
  onClose,
  onChanged,
}: {
  assignmentId: string;
  currentSession: ClassSession;
  options: ClassSession[];
  onClose: () => void;
  onChanged: () => void;
}) {
  const [selectedId, setSelectedId] = useState("");
  const updateAssignmentMutation = useUpdateAssignment();
  const isSaving = updateAssignmentMutation.isPending;
  // The selected session may stop being available after a refresh.
  const isValid = options.some((session) => session.id === selectedId);

  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open && !isSaving) onClose();
      }}
    >
      <DialogContent className="session-dialog sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="session-dialog-title">Cambiar asignación</DialogTitle>
          <DialogDescription>
            Sesión actual: {currentSession.name}, {formatDay(currentSession.start_datetime)},{" "}
            {formatSchedule(currentSession)}
          </DialogDescription>
        </DialogHeader>

        {options.length === 0 && !isSaving ? (
          <p>No hay otras sesiones a las que puedas cambiarte.</p>
        ) : (
          <FormField label="Nueva sesión:" name="session">
            <Select
              value={isValid ? selectedId : ""}
              onValueChange={setSelectedId}
              disabled={isSaving}
            >
              <SelectTrigger id="session" className="w-full min-w-0">
                <SelectValue placeholder="Seleccioná una sesión" />
              </SelectTrigger>
              <SelectContent position="popper">
                {options.map((session) => (
                  <SelectItem key={session.id} value={session.id}>
                    {session.name} · {formatDay(session.start_datetime)} ·{" "}
                    {formatSchedule(session)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </FormField>
        )}

        {updateAssignmentMutation.isError && (
          <p role="alert" className="form-error">
            {getEnrollmentErrorMessage(updateAssignmentMutation.error)}
          </p>
        )}

        <div className="flex justify-end gap-2">
          <Button size="lg" variant="outline" disabled={isSaving} onClick={onClose}>
            Cancelar
          </Button>
          <Button
            size="lg"
            disabled={isSaving || !isValid}
            onClick={() =>
              updateAssignmentMutation.mutate(
                { assignmentId, payload: { session_id: selectedId } },
                { onSuccess: onChanged },
              )
            }
          >
            {isSaving && <Loader2 className="animate-spin" />}
            {isSaving ? "Guardando..." : "Guardar cambio"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
