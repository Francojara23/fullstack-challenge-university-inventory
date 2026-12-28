export interface TokenResponse {
    access_token: string;
    token_type?: string;
}

export interface Student {
    id: string;
    first_name: string;
    last_name: string;
    email: string;
    is_active: boolean;
    role: string;
}

export interface StudentRegister {
    first_name: string;
    last_name: string;
    email: string;
    password: string;
}
