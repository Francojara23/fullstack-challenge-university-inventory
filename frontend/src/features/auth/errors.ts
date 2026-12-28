export class AuthOperationCancelledError extends Error {
    constructor() {
        super("The authentication operation was cancelled")
        this.name = "AuthOperationCancelledError"

    }
}
