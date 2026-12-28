export interface Assignment {
    id: string;
    student_id: string;
    session_id: string;
    created_at: string;
    updated_at: string;
}

export interface AssignmentCreate {
    session_id: string;
}

export interface AssignmentUpdate {
    session_id: string;
}
