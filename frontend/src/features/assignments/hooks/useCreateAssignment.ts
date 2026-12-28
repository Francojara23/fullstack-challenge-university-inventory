import { useMutation } from "@tanstack/react-query";
import { useAuth } from "@/features/auth/useAuth";
import { createAssignment } from "../api";
import type { AssignmentCreate } from "../types";
import { useRefreshEnrollments } from "./useRefreshEnrollments";

export function useCreateAssignment() {
    const { accessToken } = useAuth();
    const refreshEnrollments = useRefreshEnrollments();

    return useMutation({
        mutationFn: (payload: AssignmentCreate) => {
            if (accessToken === null) {
                throw new Error("The operation requires an authenticated session");
            }

            return createAssignment(accessToken, payload);
        },
        onSettled: refreshEnrollments,
    });
}
