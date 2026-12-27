from fastapi import Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """422 con el formato de FastAPI, pero sin ``input``.

    ``input`` repite lo que envió el cliente, incluida la contraseña.
    """
    errors = [
        {key: value for key, value in error.items() if key != "input"} for error in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": jsonable_encoder(errors)},
    )
