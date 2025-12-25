"""Role-based access control (RBAC) decorators and utilities."""
from __future__ import annotations

from functools import wraps
from typing import Callable, List

from fastapi import HTTPException, status

from app.models.user import User


def require_role(*allowed_roles: str) -> Callable:
    """
    Decorator to enforce role-based access control.
    
    Usage:
        @router.post("/{issue_id}/review")
        @require_role("admin", "reviewer")
        async def review_issue(
            issue_id: int,
            current_user: User = Depends(get_current_user)
        ):
            # Only admins and reviewers can reach this code
            ...
    
    Args:
        *allowed_roles: One or more role names that are allowed to access the endpoint.
                       User must have at least one of these roles.
    
    Raises:
        HTTPException: 403 Forbidden if user doesn't have required role
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, current_user: User, **kwargs):
            if not has_any_role(current_user, list(allowed_roles)):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied. Requires one of: {', '.join(allowed_roles)}"
                )
            return await func(*args, current_user=current_user, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, current_user: User, **kwargs):
            if not has_any_role(current_user, list(allowed_roles)):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied. Requires one of: {', '.join(allowed_roles)}"
                )
            return func(*args, current_user=current_user, **kwargs)
        
        # Return appropriate wrapper based on whether function is async
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def has_any_role(user: User, roles: List[str]) -> bool:
    """
    Check if user has any of the specified roles.
    
    Args:
        user: User object with roles attribute
        roles: List of role names to check
    
    Returns:
        True if user has at least one of the specified roles, False otherwise
    """
    if not user or not user.roles:
        return False
    
    return any(role in user.roles for role in roles)


def has_role(user: User, role: str) -> bool:
    """
    Check if user has a specific role.
    
    Args:
        user: User object with roles attribute
        role: Role name to check
    
    Returns:
        True if user has the role, False otherwise
    """
    if not user or not user.roles:
        return False
    
    return role in user.roles


def is_admin(user: User) -> bool:
    """Check if user has admin role."""
    return has_role(user, "admin")


def is_reviewer(user: User) -> bool:
    """Check if user has reviewer or admin role."""
    return has_any_role(user, ["admin", "reviewer"])


def is_viewer(user: User) -> bool:
    """Check if user has any valid role (viewer, reviewer, or admin)."""
    return has_any_role(user, ["admin", "reviewer", "viewer"])
