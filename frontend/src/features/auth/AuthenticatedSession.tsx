import { Navigate, Outlet} from "react-router";
import { useAuth } from "./useAuth";
import { SessionQueryProvider } from "./SessionQueryProvider";

/**
 * Guard for private routes: redirects to `/login` without a session and gives each session
 * its own query cache.
 */
export function AuthenticatedSession() {
    const { isInitializing, isAuthenticated, sessionId } = useAuth();

    if (isInitializing){
        return <div>Verificando sesión...</div>
    }
    if (!isAuthenticated || sessionId === null) {
        return <Navigate to="/login" replace/>
    }
    return ( 
    <SessionQueryProvider key={sessionId}>
        <Outlet />
    </SessionQueryProvider>
    );
}
