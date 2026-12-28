from fastapi import HTTPException, status


def invalid_credentials_exception() -> HTTPException:
    """Generic login 401; same message for any cause of failure."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def invalid_api_key_exception() -> HTTPException:
    """401 when the administrative API key is missing or does not match."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid API key",
        headers={"WWW-Authenticate": "ApiKey"},
    )


def not_own_student_exception() -> HTTPException:
    """403 when a student tries to operate on another student's account."""
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You can only operate on your own user",
    )


def authentication_not_validated() -> HTTPException:
    """401 for authenticated requests with a missing or invalid token, or an inactive account."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication",
        headers={"WWW-Authenticate": "Bearer"},
    )
