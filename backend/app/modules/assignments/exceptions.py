class AssignmentError(Exception):
    """Reason why an enrollment cannot be made."""


class StudentNotActiveError(AssignmentError):
    """The student does not exist or was deactivated."""


class SessionNotAvailableError(AssignmentError):
    """The session does not exist, was deactivated or has already ended."""


class AlreadyEnrolledError(AssignmentError):
    """The student is already enrolled in that session."""


class ScheduleConflictError(AssignmentError):
    """The schedule overlaps with another of the student's sessions."""


class SessionFullError(AssignmentError):
    """The session has no available capacity."""
