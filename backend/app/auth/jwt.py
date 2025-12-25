"""JWT validation and user extraction."""
from __future__ import annotations

import logging
from typing import Optional

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.auth.config import auth_settings
from app.db.session import get_db
from app.models.user import User

logger = logging.getLogger(__name__)
security = HTTPBearer()

# Cache Auth0 JWKS (public keys for signature verification)
_jwks_cache: Optional[dict] = None


async def get_auth0_jwks() -> dict:
    """Fetch Auth0 JSON Web Key Set (JWKS) for token verification."""
    global _jwks_cache
    
    if _jwks_cache is None:
        url = f"https://{auth_settings.auth0_domain}/.well-known/jwks.json"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                _jwks_cache = response.json()
                logger.info("Auth0 JWKS loaded successfully")
        except Exception as e:
            logger.error(f"Failed to fetch Auth0 JWKS: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication service unavailable"
            )
    
    return _jwks_cache


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Validate JWT token and return authenticated user.
    
    Token must be a valid Auth0 JWT with:
    - Valid signature (verified against Auth0 JWKS)
    - Correct audience (API identifier)
    - Correct issuer (Auth0 domain)
    - Not expired
    
    Creates user in database if first login.
    """
    # Emergency bypass for development/testing (NEVER enable in production)
    if auth_settings.emergency_auth_bypass:
        logger.warning("⚠️  EMERGENCY AUTH BYPASS ACTIVE - This is INSECURE!")
        emergency_user = db.query(User).filter_by(email="admin@localhost").first()
        if not emergency_user:
            emergency_user = User(
                auth0_id="emergency-bypass",
                email="admin@localhost",
                roles=["admin"],
                is_active=True
            )
            db.add(emergency_user)
            db.commit()
            db.refresh(emergency_user)
        return emergency_user
    
    token = credentials.credentials
    
    try:
        # Get signing keys from Auth0
        jwks = await get_auth0_jwks()
        
        # Decode JWT header to find key ID
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        
        # Find matching key
        rsa_key = None
        for key in jwks.get("keys", []):
            if key["kid"] == kid:
                rsa_key = {
                    "kty": key["kty"],
                    "kid": key["kid"],
                    "use": key["use"],
                    "n": key["n"],
                    "e": key["e"]
                }
                break
        
        if rsa_key is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to find appropriate key",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        # Verify JWT signature and decode claims
        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=[auth_settings.jwt_algorithm],
            audience=auth_settings.auth0_api_audience,
            issuer=auth_settings.jwt_issuer
        )
        
        # Extract user information
        auth0_user_id = payload.get("sub")
        email = payload.get("email", payload.get("name", "unknown@example.com"))
        
        # Extract roles from custom claims (configured in Auth0 Actions)
        namespace = "https://erp-self-heal.com"
        roles = payload.get(f"{namespace}/roles", [])
        
        # Default to viewer if no roles specified
        if not roles:
            roles = ["viewer"]
        
        if not auth0_user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing subject",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        # Find or create user in database
        user = db.query(User).filter_by(auth0_id=auth0_user_id).first()
        
        if not user:
            # First login - create user
            user = User(
                auth0_id=auth0_user_id,
                email=email,
                roles=roles,
                is_active=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            logger.info(f"Created new user: {email} with roles: {roles}")
        else:
            # Update roles in case they changed in Auth0
            if user.roles != roles:
                user.roles = roles
                db.commit()
                logger.info(f"Updated roles for {email}: {roles}")
        
        return user
        
    except JWTError as e:
        logger.error(f"JWT validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during authentication: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error"
        )


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Get current user if authenticated, otherwise return None.
    Use this for endpoints that support both authenticated and anonymous access.
    """
    if credentials is None:
        return None
    
    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None
