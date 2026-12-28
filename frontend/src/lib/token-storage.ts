// The token lives in sessionStorage: it is lost when the tab closes and is not shared
// between tabs.
const TOKEN_KEY = "university_enrollment_access_token";

export function setAccessToken(token: string): void {
    sessionStorage.setItem(TOKEN_KEY, token);
}

export function getAccessToken(): string | null {
    return sessionStorage.getItem(TOKEN_KEY);
}

export function removeAccessToken(): void {
    sessionStorage.removeItem(TOKEN_KEY);
}
