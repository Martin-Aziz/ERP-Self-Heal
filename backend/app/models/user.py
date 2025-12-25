"""User model for authentication."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import ARRAY, Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    """
    User model for authentication and authorization.
    
    Users are created automatically on first login via Auth0.
    Roles are synced from Auth0 on each login.
    """
    
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Auth0 user ID (e.g., "auth0|123456" or "google-oauth2|123456")
    auth0_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    
    # User email (from Auth0)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    
    # Roles: ["admin", "reviewer", "viewer"]
    # - admin: Full access (CRUD, settings, user management)
    # - reviewer: Can review issues, export reports
    # - viewer: Read-only access
    roles: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    
    # Account status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', roles={self.roles})>"
    
    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return "admin" in self.roles
    
    @property
    def is_reviewer(self) -> bool:
        """Check if user can review issues (admin or reviewer)."""
        return "admin" in self.roles or "reviewer" in self.roles
    
    @property
    def is_viewer(self) -> bool:
        """Check if user has any valid role."""
        return bool(self.roles)
