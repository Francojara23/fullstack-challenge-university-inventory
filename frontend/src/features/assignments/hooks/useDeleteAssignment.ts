import { useMutation } from "@tanstack/react-query";
import { useAuth } from "@/features/auth/useAuth";
import { deleteAssignment } from "../api";
import { useRefreshEnrollments } from "./useRefreshEnrollments";

export function useDeleteAssignment() {
    const { accessToken } = useAuth();
    const refreshEnrollments = useRefreshEnrollments();

    return useMutation({
        mutationFn: (assignmentId: string) => {
            if (accessToken === null) {
                throw new Error("The operation requires an authenticated session");
            }

            return deleteAssignment(accessToken, assignmentId);
        },
        onSettled: refreshEnrollments,
    });
}
