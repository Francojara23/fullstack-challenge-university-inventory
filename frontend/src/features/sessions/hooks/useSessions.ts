import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/features/auth/useAuth";
import { getSessions } from "../api";

export function useSessions() {
    const { accessToken } = useAuth();

    return useQuery({
        queryKey: ["sessions"],
        queryFn: ({ signal }) => {
            if (accessToken === null) {
                throw new Error("The operation requires an authenticated session");
            }

            return getSessions(accessToken, signal);
        },
        enabled: accessToken !== null,
    });
}
