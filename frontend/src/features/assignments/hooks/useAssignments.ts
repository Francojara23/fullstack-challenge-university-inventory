import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/features/auth/useAuth";
import { getAssignments } from "../api";

export function useAssignments() {
    const { accessToken } = useAuth();

    return useQuery({
        queryKey: ["assignments"],
        queryFn: ({ signal }) => {
            if (accessToken === null) {
                throw new Error("The operation requires an authenticated session");
            }

            return getAssignments(accessToken, signal);
        },
        enabled: accessToken !== null,
    });
}
