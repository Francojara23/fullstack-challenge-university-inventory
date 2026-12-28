import { Loader2 } from "lucide-react";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { formatDay, formatSchedule } from "@/features/sessions/dates";
import type { ClassSession } from "@/features/sessions/types";
import { useDeleteAssignment } from "./hooks/useDeleteAssignment";

export function DeleteAssignmentDialog({
  assignmentId,
  session,
  onClose,
  onDeleted,
}: {
  assignmentId: string;
  session: ClassSession | undefined;
  onClose: () => void;
  onDeleted: () => void;
}) {
  const deleteAssignmentMutation = useDeleteAssignment();
  const isDeleting = deleteAssignmentMutation.isPending;

  return (
    <AlertDialog
      open
      onOpenChange={(open) => {
        if (!open && !isDeleting) onClose();
      }}
    >
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>¿Eliminar la asignación?</AlertDialogTitle>
          <AlertDialogDescription>
            {session
              ? `Vas a perder tu lugar en ${session.name}, ${formatDay(session.start_datetime)}, ${formatSchedule(session)}.`
              : "La sesión finalizó o ya no está disponible."}
          </AlertDialogDescription>
        </AlertDialogHeader>
        {deleteAssignmentMutation.isError && (
          <p role="alert" className="form-error">
            No se pudo eliminar la asignación. Intentá nuevamente.
          </p>
        )}
        <AlertDialogFooter>
          <AlertDialogCancel disabled={isDeleting}>Cancelar</AlertDialogCancel>
          <Button
            variant="destructive"
            disabled={isDeleting}
            onClick={() =>
              deleteAssignmentMutation.mutate(assignmentId, { onSuccess: onDeleted })
            }
          >
            {isDeleting && <Loader2 className="animate-spin" />}
            {isDeleting ? "Eliminando..." : "Eliminar"}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
