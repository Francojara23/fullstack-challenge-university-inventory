from fastapi import HTTPException, status


def invalid_credentials_exception() -> HTTPException:
    """401 genérico del login; mismo mensaje para cualquier causa de fallo."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales incorrectas",
        headers={"WWW-Authenticate": "Bearer"},
    )


def authentication_not_validated() -> HTTPException:
    """401 para requests autenticados con token ausente, inválido o cuenta inactiva."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar la autenticación",
        headers={"WWW-Authenticate": "Bearer"},
    )
