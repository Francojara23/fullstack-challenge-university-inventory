from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.students.enums import UniversityRole


class StudentCreate(BaseModel):
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    email: EmailStr = Field(max_length=254)
    password: str = Field(max_length=128)
    role: UniversityRole = UniversityRole.STUDENT

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("El nombre y apellido deben ser texto")  # noqa: TRY004
        # PostgreSQL no admite el carácter nulo en columnas de texto.
        if "\x00" in value:
            raise ValueError("El nombre y apellido no pueden contener caracteres nulos")
        return value.strip()

    @field_validator("first_name", "last_name", "email", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("El campo no puede ser null")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("role")
    @classmethod
    def validate_student_role(cls, value: UniversityRole) -> UniversityRole:
        if value != UniversityRole.STUDENT:
            raise ValueError("El rol debe ser STUDENT")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("La contraseña no puede estar vacía")
        if len(value) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("La contraseña debe incluir letras y números")
        return value


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    email: EmailStr = Field(min_length=2, max_length=254)
    is_active: bool
    role: UniversityRole


class StudentUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=2, max_length=100)
    last_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = Field(default=None, min_length=2, max_length=254)
    role: UniversityRole | None = None

    @field_validator("first_name", "last_name", "email", "role", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("El campo no puede ser null")
        return value

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("El nombre y apellido deben ser texto")  # noqa: TRY004
        # PostgreSQL no admite el carácter nulo en columnas de texto.
        if "\x00" in value:
            raise ValueError("El nombre y apellido no pueden contener caracteres nulos")
        return value.strip()

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("role")
    @classmethod
    def validate_student_role(cls, value: UniversityRole) -> UniversityRole:
        if value != UniversityRole.STUDENT:
            raise ValueError("El rol debe ser STUDENT")
        return value
