import { useMutation } from "@tanstack/react-query";
import { useAuth } from "@/features/auth/useAuth";
import { updateAssignment } from "../api";
import type { AssignmentUpdate } from "../types";
import { useRefreshEnrollments } from "./useRefreshEnrollments";

export function useUpdateAssignment() {
    const { accessToken } = useAuth();
    const refreshEnrollments = useRefreshEnrollments();

    return useMutation({
        mutationFn: ({
            assignmentId,
            payload,
        }: {
            assignmentId: string;
            payload: AssignmentUpdate;
        }) => {
            if (accessToken === null) {
                throw new Error("The operation requires an authenticated session");
            }

            return updateAssignment(accessToken, assignmentId, payload);
        },
        onSettled: refreshEnrollments,
    });
}
