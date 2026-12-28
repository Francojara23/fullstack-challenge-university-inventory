from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.modules.auth.exceptions import invalid_credentials_exception
from app.modules.auth.schema import LoginRequest, TokenResponse
from app.modules.students.repository import StudentRepository

student_repository = StudentRepository()

# Dummy Argon2 hash: verified when the email does not exist so that the response time
# resembles that of an existing email and does not leak which accounts exist.
DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$W7qdlSRdU3ASfDZfzuU/Rg$3RU9Dyf03mjO+YA6RhU1WKSuz+Ej6vWQW4EO/kBz2GU"  # noqa: E501


class AuthService:
    def login(self, credentials: LoginRequest, db: Session) -> TokenResponse:
        normalized_email = credentials.email.strip().lower()
        student = student_repository.get_by_email(normalized_email, db)

        if student is None:
            verify_password(credentials.password, DUMMY_HASH)
            raise invalid_credentials_exception()

        password_is_valid = verify_password(credentials.password, student.password_hash)

        if not password_is_valid:
            raise invalid_credentials_exception()

        access_token = create_access_token(student.id)

        return TokenResponse(access_token=access_token, token_type="bearer")
