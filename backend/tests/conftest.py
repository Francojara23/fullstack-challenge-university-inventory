import os
from pathlib import Path

import pytest

# ``app`` lee el entorno al importarse: se fija acá, antes de cualquier import suyo, para que
# la suite no dependa del .env de desarrollo. Los valores son ficticios.
os.environ.update(
    {
        "PYTHON_DOTENV_DISABLED": "true",
        "JWT_SECRET_KEY": "clave-ficticia-solo-para-tests-" + "0123456789" * 4,
        "JWT_ACCESS_TOKEN_EXPIRE_MINUTES": "30",
        "ADMIN_API_KEY": "api-key-ficticia-solo-para-tests",
    }
)

TESTS_ROOT = Path(__file__).resolve().parent
MARKER_BY_FOLDER = {
    "unit": "regla de negocio que se decide solo con los datos de entrada; sin BD, API ni .env",
    "integration": "usa PostgreSQL de test o el cableado de la aplicación",
}


def pytest_configure(config: pytest.Config) -> None:
    for marker, description in MARKER_BY_FOLDER.items():
        config.addinivalue_line("markers", f"{marker}: {description}")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Marca cada test según su carpeta, para seleccionarlo con ``pytest -m <marker>``."""
    for item in items:
        folder = item.path.relative_to(TESTS_ROOT).parts[0]
        if folder in MARKER_BY_FOLDER:
            item.add_marker(folder)
