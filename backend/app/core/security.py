import os
from datetime import UTC, datetime, timedelta, timezone  # noqa: F401
from uuid import UUID, uuid4

import jwt
from dotenv import load_dotenv
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

load_dotenv()
password_hash = PasswordHash.recommended()
JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    hashed_password = password_hash.hash(password)
    return hashed_password


def verify_password(plain_password: str, hashed_password: str) -> bool:
    password_verify = password_hash.verify(plain_password, hashed_password)
    return password_verify


def create_access_token(student_id: UUID) -> str:
    time_now = datetime.now(UTC)
    vencimiento = time_now + timedelta(minutes=int(os.environ["JWT_ACCESS_TOKEN_EXPIRE_MINUTES"]))

    payload = {
        "sub": str(student_id),
        "exp": vencimiento,
        "jti": str(uuid4()),
    }

    # Firmar el contenido
    token = jwt.encode(payload, os.environ["JWT_SECRET_KEY"], algorithm=JWT_ALGORITHM)
    return token


def decode_access_token(token: str) -> UUID:
    secret_key = os.environ["JWT_SECRET_KEY"]
    try:
        payload = jwt.decode(
            token,
            secret_key,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        student_id = UUID(payload["sub"])

    except (InvalidTokenError, ValueError, TypeError) as exc:
        raise ValueError("Token inválido") from exc

    return student_id
