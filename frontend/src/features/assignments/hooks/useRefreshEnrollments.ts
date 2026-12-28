import { useQueryClient } from "@tanstack/react-query";

/**
 * Refresh enrollments and session capacity. Mutations call it on error too: a rejection
 * means the displayed data is outdated.
 */
export function useRefreshEnrollments() {
    const queryClient = useQueryClient();

    return async (): Promise<void> => {
        await Promise.all([
            queryClient.invalidateQueries({ queryKey: ["assignments"] }),
            queryClient.invalidateQueries({ queryKey: ["sessions"] }),
        ]);
    };
}
