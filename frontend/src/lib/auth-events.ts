type UnauthorizedListener = () => void;

// Session "generation": it advances on every init/login/logout/unmount. HTTP clients
// capture it when created, and a 401 only counts if both the generation and the token are
// still current, so late responses from previous sessions do not close the active one.
let authGeneration = 0;
let activeToken: string | null = null;

const listeners = new Set<UnauthorizedListener>();

export function getAuthGeneration(): number {
    return authGeneration;
}

/** Invalidate the current generation and forget the active token. */
export function advanceAuthGeneration(): void {
    authGeneration += 1;
    activeToken = null;
}

/** Set the token of the current session (the only one whose 401 counts). */
export function setActiveAuthToken(token: string): void {
    activeToken = token;
}

/** Subscribe a listener for current 401s; returns the unsubscribe function. */
export function subscribeUnauthorized(
    listener: UnauthorizedListener
): () => void {
    listeners.add(listener);

    return () => {
        listeners.delete(listener);
    };
}

/**
 * Notify the listeners of a 401, ignoring it if `generation` or `token` are not the
 * current ones.
 */
export function notifyUnauthorized(
    generation: number,
    token: string
): void {
    if (
        generation !== authGeneration ||
        activeToken === null ||
        token !== activeToken
    ) {
        return;
    }

    for (const listener of listeners) {
        listener();
    }
}
