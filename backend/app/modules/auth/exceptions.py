from fastapi import HTTPException, status


def invalid_credentials_exception() -> HTTPException:
    """401 genérico del login; mismo mensaje para cualquier causa de fallo."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales incorrectas",
        headers={"WWW-Authenticate": "Bearer"},
    )


def invalid_api_key_exception() -> HTTPException:
    """401 cuando la API key administrativa falta o no coincide."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="API key ausente o inválida",
        headers={"WWW-Authenticate": "ApiKey"},
    )


def not_own_student_exception() -> HTTPException:
    """403 cuando un estudiante intenta operar sobre la cuenta de otro."""
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Solo podés operar sobre tu propio usuario",
    )


def authentication_not_validated() -> HTTPException:
    """401 para requests autenticados con token ausente, inválido o cuenta inactiva."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar la autenticación",
        headers={"WWW-Authenticate": "Bearer"},
    )
