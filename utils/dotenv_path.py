"""Single source for project .env absolute path (same folder as app.py)."""
import os

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DOTENV_ABSPATH = os.path.normpath(os.path.join(_PROJECT_ROOT, ".env"))


def get_dotenv_abspath():
    return DOTENV_ABSPATH


def get_project_root():
    return _PROJECT_ROOT
