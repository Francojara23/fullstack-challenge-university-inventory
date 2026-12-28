import { HttpError } from "@/lib/http-client";

/** Message for a rejected enrollment, when creating it or changing its session. */
export function getEnrollmentErrorMessage(error: Error): string {
    if (error instanceof HttpError) {
        if (error.status === 404) {
            return "La sesión o la asignación ya no está disponible.";
        }
        if (error.status === 409) {
            return "No es posible inscribirte: la sesión no tiene cupo, ya estás inscripto o se superpone con otra de tus sesiones.";
        }
    }
    return "No se pudo guardar la asignación. Intentá nuevamente.";
}
