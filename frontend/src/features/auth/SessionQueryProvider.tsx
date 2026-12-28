import { useState, useEffect } from "react";
import type { ReactNode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { createQueryClient } from "@/lib/query-client";


interface SessionQueryProviderProps {
    children: ReactNode;
}

/** Provide the session's `QueryClient` and clear it on unmount so no data leaks between sessions. */
export function SessionQueryProvider({children}: SessionQueryProviderProps) {
    const [queryClient] = useState(createQueryClient);

    useEffect(() => {
      return () => {
        void queryClient.cancelQueries();
        queryClient.clear();
      }
    }, [queryClient])
    
    return (
        <QueryClientProvider client={queryClient}>
            {children}
        </QueryClientProvider>
    )
}
