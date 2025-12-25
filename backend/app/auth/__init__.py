"""Authentication and authorization module."""
from app.auth.config import AuthSettings, auth_settings
from app.auth.jwt import get_current_user, security
from app.auth.permissions import require_role

__all__ = [
    "AuthSettings",
    "auth_settings",
    "get_current_user",
    "security",
    "require_role",
]
