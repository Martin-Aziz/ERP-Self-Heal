"""Authentication configuration."""
from __future__ import annotations

from pydantic_settings import BaseSettings


class AuthSettings(BaseSettings):
    """Auth0 configuration settings."""

    # Auth0 settings
    auth0_domain: str = "dev-example.us.auth0.com"
    auth0_client_id: str = ""
    auth0_client_secret: str = ""
    auth0_api_audience: str = "https://api.erp-self-heal.com"
    
    # JWT settings
    jwt_algorithm: str = "RS256"
    
    # Emergency bypass (ONLY for development/emergency)
    emergency_auth_bypass: bool = False
    
    @property
    def jwt_issuer(self) -> str:
        """JWT issuer URL."""
        return f"https://{self.auth0_domain}/"
    
    class Config:
        env_file = ".env"
        extra = "ignore"


auth_settings = AuthSettings()  # type: ignore[call-arg]
