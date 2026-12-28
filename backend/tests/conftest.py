import os
from pathlib import Path

import pytest

# ``app`` reads the environment on import: it is set here, before importing any of it, so that
# the suite does not depend on the development .env. The values are fake.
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
    "unit": "business rule decided from the input data alone; no database, API or .env",
    "integration": "uses the test PostgreSQL or the application wiring",
}


def pytest_configure(config: pytest.Config) -> None:
    for marker, description in MARKER_BY_FOLDER.items():
        config.addinivalue_line("markers", f"{marker}: {description}")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark each test by its folder, so it can be selected with ``pytest -m <marker>``."""
    for item in items:
        folder = item.path.relative_to(TESTS_ROOT).parts[0]
        if folder in MARKER_BY_FOLDER:
            item.add_marker(folder)
