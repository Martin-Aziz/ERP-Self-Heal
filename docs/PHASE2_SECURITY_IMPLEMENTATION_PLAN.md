# Phase 2: Security Implementation Plan

**Priority:** 🔴 **CRITICAL** (Production Blocker)  
**Timeline:** 2 weeks  
**Owner:** Security Team + Backend Engineers

---

## 🎯 Objectives

Transform ERP-Self-Heal from MVP (no auth) to **production-ready** with enterprise-grade security:

1. ✅ OAuth 2.0 + JWT Authentication
2. ✅ Role-Based Access Control (RBAC)
3. ✅ HTTPS/TLS Encryption
4. ✅ Secrets Management (Vault/AWS Secrets Manager)
5. ✅ Rate Limiting & CSRF Protection
6. ✅ Security Headers & CSP
7. ✅ Audit Logging with User Attribution

---

## 📋 Implementation Checklist

### Week 1: Authentication & Authorization

#### Task 1.1: OAuth 2.0 Integration (Auth0)

**Why Auth0:**
- ✅ Industry standard (used by 200k+ companies)
- ✅ Built-in MFA, social logins, user management
- ✅ Free tier: 7,000 active users
- ✅ SOC 2 Type II certified
- ✅ FastAPI integration via `fastapi-users`

**Setup Steps:**

1. **Create Auth0 Application**
   ```bash
   # Login to Auth0 Dashboard: https://manage.auth0.com
   # Navigate to: Applications → Create Application
   # Type: Single Page Application
   # Name: ERP-Self-Heal Production
   
   # Settings:
   Allowed Callback URLs: https://your-domain.com/callback
   Allowed Logout URLs: https://your-domain.com
   Allowed Web Origins: https://your-domain.com
   ```

2. **Configure Backend (`backend/app/auth/`)** (NEW)

   **File: `backend/app/auth/config.py`**
   ```python
   from pydantic_settings import BaseSettings
   
   class AuthSettings(BaseSettings):
       auth0_domain: str
       auth0_client_id: str
       auth0_client_secret: str
       auth0_api_audience: str
       jwt_algorithm: str = "RS256"
       jwt_issuer: str = "https://{auth0_domain}/"
       
       class Config:
           env_file = ".env"
   
   auth_settings = AuthSettings()
   ```

   **File: `backend/app/auth/jwt.py`**
   ```python
   from typing import Optional
   from fastapi import Depends, HTTPException, status
   from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
   from jose import jwt, JWTError
   import httpx
   
   from app.auth.config import auth_settings
   from app.models.user import User
   from app.db.session import get_db
   from sqlalchemy.orm import Session
   
   security = HTTPBearer()
   
   # Cache Auth0 JWKS (public keys for signature verification)
   _jwks_cache: Optional[dict] = None
   
   async def get_auth0_jwks():
       global _jwks_cache
       if _jwks_cache is None:
           url = f"https://{auth_settings.auth0_domain}/.well-known/jwks.json"
           async with httpx.AsyncClient() as client:
               response = await client.get(url)
               _jwks_cache = response.json()
       return _jwks_cache
   
   async def get_current_user(
       credentials: HTTPAuthorizationCredentials = Depends(security),
       db: Session = Depends(get_db)
   ) -> User:
       token = credentials.credentials
       
       try:
           # Verify JWT signature + claims
           jwks = await get_auth0_jwks()
           header = jwt.get_unverified_header(token)
           key = next(k for k in jwks["keys"] if k["kid"] == header["kid"])
           
           payload = jwt.decode(
               token,
               key,
               algorithms=[auth_settings.jwt_algorithm],
               audience=auth_settings.auth0_api_audience,
               issuer=auth_settings.jwt_issuer
           )
           
           # Extract user info from JWT claims
           user_id = payload.get("sub")  # Auth0 user ID
           email = payload.get("email")
           roles = payload.get("https://your-domain.com/roles", [])
           
           # Find or create user in database
           user = db.query(User).filter_by(auth0_id=user_id).first()
           if not user:
               user = User(
                   auth0_id=user_id,
                   email=email,
                   roles=roles,
                   is_active=True
               )
               db.add(user)
               db.commit()
               db.refresh(user)
           
           return user
           
       except JWTError as e:
           raise HTTPException(
               status_code=status.HTTP_401_UNAUTHORIZED,
               detail="Invalid authentication credentials",
               headers={"WWW-Authenticate": "Bearer"}
           )
   ```

   **File: `backend/app/models/user.py`** (NEW)
   ```python
   from sqlalchemy import Column, Integer, String, Boolean, ARRAY
   from sqlalchemy.orm import Mapped, mapped_column
   from app.db.base import Base
   
   class User(Base):
       __tablename__ = "users"
       
       id: Mapped[int] = mapped_column(primary_key=True)
       auth0_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
       email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
       roles: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
       is_active: Mapped[bool] = mapped_column(Boolean, default=True)
       created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
       last_login: Mapped[datetime] = mapped_column(DateTime, nullable=True)
   ```

3. **Configure Frontend (`frontend/src/auth/`)** (NEW)

   **Install Auth0 SDK:**
   ```bash
   cd frontend
   npm install @auth0/auth0-react
   ```

   **File: `frontend/src/auth/Auth0Provider.tsx`**
   ```tsx
   import { Auth0Provider } from '@auth0/auth0-react';
   import { ReactNode } from 'react';
   
   const auth0Config = {
     domain: import.meta.env.VITE_AUTH0_DOMAIN,
     clientId: import.meta.env.VITE_AUTH0_CLIENT_ID,
     authorizationParams: {
       redirect_uri: window.location.origin + '/callback',
       audience: import.meta.env.VITE_AUTH0_API_AUDIENCE,
       scope: 'openid profile email'
     }
   };
   
   export default function Auth0ProviderWrapper({ children }: { children: ReactNode }) {
     return (
       <Auth0Provider {...auth0Config}>
         {children}
       </Auth0Provider>
     );
   }
   ```

   **File: `frontend/src/api/client.ts`** (UPDATE)
   ```typescript
   import { useAuth0 } from '@auth0/auth0-react';
   
   export function useApiClient() {
     const { getAccessTokenSilently } = useAuth0();
     
     async function fetchWithAuth(url: string, options: RequestInit = {}) {
       const token = await getAccessTokenSilently();
       
       const headers = {
         ...options.headers,
         'Authorization': `Bearer ${token}`,
         'Content-Type': 'application/json'
       };
       
       const response = await fetch(url, { ...options, headers });
       
       if (!response.ok) {
         if (response.status === 401) {
           // Token expired, Auth0 will auto-refresh
           throw new Error('Unauthorized');
         }
         throw new Error(`HTTP ${response.status}`);
       }
       
       return response.json();
     }
     
     return { fetchWithAuth };
   }
   ```

4. **Update API Routes** (protect with auth)

   **File: `backend/app/api/routes/issues.py`**
   ```python
   from app.auth.jwt import get_current_user
   from app.models.user import User
   
   @router.get("")
   async def list_issues(
       db: Session = Depends(get_db),
       current_user: User = Depends(get_current_user)  # ← NEW
   ):
       # Now we know WHO is making the request
       issues = db.query(Issue).filter_by(status="open").all()
       return {"items": [IssueResponse.from_orm(i) for i in issues]}
   ```

5. **Environment Variables**

   **`.env` additions:**
   ```bash
   # Auth0 Configuration
   AUTH0_DOMAIN=your-tenant.us.auth0.com
   AUTH0_CLIENT_ID=your_client_id
   AUTH0_CLIENT_SECRET=your_client_secret
   AUTH0_API_AUDIENCE=https://api.your-domain.com
   ```

   **`frontend/.env.local` additions:**
   ```bash
   VITE_AUTH0_DOMAIN=your-tenant.us.auth0.com
   VITE_AUTH0_CLIENT_ID=your_client_id
   VITE_AUTH0_API_AUDIENCE=https://api.your-domain.com
   ```

---

#### Task 1.2: Role-Based Access Control (RBAC)

**Roles Definition:**

| Role | Permissions | Use Case |
|------|------------|----------|
| **admin** | Full CRUD, settings, user management | Finance director, IT admin |
| **reviewer** | Read issues, submit reviews, export reports | Finance analyst, auditor |
| **viewer** | Read-only access (no review actions) | Manager, compliance observer |

**Implementation:**

**File: `backend/app/auth/permissions.py`** (NEW)
```python
from functools import wraps
from fastapi import HTTPException, status
from app.models.user import User

def require_role(*allowed_roles: str):
    """Decorator to enforce role-based access control."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User, **kwargs):
            if not any(role in current_user.roles for role in allowed_roles):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Requires one of: {', '.join(allowed_roles)}"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

# Usage example:
@router.post("/{issue_id}/review")
@require_role("admin", "reviewer")
async def review_issue(
    issue_id: int,
    data: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only admins and reviewers can reach this code
    ...
```

**Auth0 Role Configuration:**

1. Enable RBAC in Auth0 Dashboard:
   ```
   Settings → API → Your API → RBAC Settings
   ✅ Enable RBAC
   ✅ Add Permissions in the Access Token
   ```

2. Create Roles:
   ```
   User Management → Roles → Create Role
   - Name: admin
     Permissions: read:issues, write:issues, read:settings, write:settings, review:issues
   
   - Name: reviewer
     Permissions: read:issues, review:issues
   
   - Name: viewer
     Permissions: read:issues
   ```

3. Create Custom Action (add roles to JWT):
   ```javascript
   // Auth0 Dashboard → Actions → Flows → Login
   exports.onExecutePostLogin = async (event, api) => {
     const namespace = 'https://your-domain.com';
     if (event.authorization) {
       api.idToken.setCustomClaim(`${namespace}/roles`, event.authorization.roles);
       api.accessToken.setCustomClaim(`${namespace}/roles`, event.authorization.roles);
     }
   };
   ```

---

### Week 2: Infrastructure Security

#### Task 2.1: HTTPS/TLS Configuration

**Option A: Nginx Reverse Proxy (Recommended)**

**File: `nginx/nginx.conf`** (NEW)
```nginx
upstream api_backend {
    server api:8000;
}

upstream frontend {
    server frontend:5173;
}

server {
    listen 80;
    server_name your-domain.com;
    
    # Redirect HTTP → HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    # TLS Configuration
    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256';
    ssl_prefer_server_ciphers on;
    
    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    
    # Content Security Policy
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self' https://your-tenant.us.auth0.com;" always;
    
    # API Proxy
    location /api/ {
        proxy_pass http://api_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Rate limiting (100 req/min per IP)
        limit_req zone=api_limit burst=20 nodelay;
    }
    
    # Frontend Proxy
    location / {
        proxy_pass http://frontend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}

# Rate limiting zone
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=100r/m;
```

**Docker Compose Update:**
```yaml
services:
  nginx:
    image: nginx:alpine
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certs:/etc/nginx/certs:ro
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - api
      - frontend
    restart: unless-stopped
```

**Generate Self-Signed Cert (Development):**
```bash
mkdir -p certs
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout certs/privkey.pem \
  -out certs/fullchain.pem \
  -subj "/CN=localhost"
```

**Production: Let's Encrypt (Free SSL):**
```bash
# Install certbot
sudo apt-get install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# Auto-renewal (cron job)
0 0 * * * certbot renew --quiet
```

---

#### Task 2.2: Secrets Management (AWS Secrets Manager)

**Why AWS Secrets Manager:**
- ✅ Automatic rotation
- ✅ Encryption at rest (KMS)
- ✅ Audit logging (CloudTrail)
- ✅ Cost: $0.40/secret/month + $0.05/10k API calls

**Setup:**

1. **Create Secrets in AWS Console:**
   ```bash
   # Using AWS CLI
   aws secretsmanager create-secret \
     --name erp-self-heal/prod/database \
     --secret-string '{"username":"erp","password":"CHANGE_ME"}'
   
   aws secretsmanager create-secret \
     --name erp-self-heal/prod/auth0 \
     --secret-string '{"client_id":"...","client_secret":"..."}'
   
   aws secretsmanager create-secret \
     --name erp-self-heal/prod/openai \
     --secret-string '{"api_key":"sk-..."}'
   ```

2. **Update Backend to Fetch Secrets:**

   **Install SDK:**
   ```bash
   pip install boto3
   ```

   **File: `backend/app/core/secrets.py`** (NEW)
   ```python
   import json
   import boto3
   from functools import lru_cache
   
   @lru_cache()
   def get_secret(secret_name: str) -> dict:
       """Fetch secret from AWS Secrets Manager (cached)."""
       client = boto3.client('secretsmanager', region_name='us-east-1')
       
       try:
           response = client.get_secret_value(SecretId=secret_name)
           return json.loads(response['SecretString'])
       except Exception as e:
           # Fallback to environment variables in development
           print(f"Warning: Could not fetch secret {secret_name}: {e}")
           return {}
   
   # Usage:
   db_secret = get_secret('erp-self-heal/prod/database')
   DATABASE_URL = f"postgresql+psycopg://{db_secret['username']}:{db_secret['password']}@db:5432/erp_self_heal"
   ```

3. **IAM Policy (Attach to ECS Task Role):**
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "secretsmanager:GetSecretValue",
           "secretsmanager:DescribeSecret"
         ],
         "Resource": "arn:aws:secretsmanager:us-east-1:*:secret:erp-self-heal/*"
       },
       {
         "Effect": "Allow",
         "Action": "kms:Decrypt",
         "Resource": "arn:aws:kms:us-east-1:*:key/*"
       }
     ]
   }
   ```

---

#### Task 2.3: Rate Limiting & CSRF Protection

**Rate Limiting (slowapi):**

**Install:**
```bash
pip install slowapi
```

**File: `backend/app/main.py`** (UPDATE)
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])

def create_app() -> FastAPI:
    app = FastAPI(...)
    
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    
    return app

# Apply to specific routes:
@router.post("/ingestion/upload")
@limiter.limit("10/minute")  # More aggressive for uploads
def upload_file(...):
    ...
```

**CSRF Protection:**

**Install:**
```bash
pip install fastapi-csrf-protect
```

**File: `backend/app/main.py`** (UPDATE)
```python
from fastapi_csrf_protect import CsrfProtect
from fastapi_csrf_protect.exceptions import CsrfProtectError

@app.exception_handler(CsrfProtectError)
def csrf_protect_exception_handler(request, exc):
    return JSONResponse(
        status_code=403,
        content={"detail": "CSRF token verification failed"}
    )

# Generate CSRF token endpoint:
@router.get("/csrf-token")
def get_csrf_token(csrf_protect: CsrfProtect = Depends()):
    response = JSONResponse({"csrf_token": csrf_protect.generate_csrf()})
    csrf_protect.set_csrf_cookie(response)
    return response

# Validate on state-changing requests:
@router.post("/issues/{id}/review")
async def review_issue(
    csrf_protect: CsrfProtect = Depends(),
    csrf_token: str = Header(...)
):
    await csrf_protect.validate_csrf(csrf_token)
    ...
```

---

#### Task 2.4: Audit Logging with User Attribution

**File: `backend/app/services/audit/audit_service.py`** (UPDATE)
```python
def record_event(
    self,
    db: Session,
    *,
    event_type: str,
    payload: dict,
    actor: str = "local-user",  # ← Now from current_user
    user_id: Optional[int] = None,  # ← NEW
    user_email: Optional[str] = None  # ← NEW
) -> AuditEvent:
    # ... existing hash chain logic ...
    
    ev = AuditEvent(
        event_type=event_type,
        actor=actor,
        user_id=user_id,  # ← Store user ID
        user_email=user_email,  # ← Store email for readability
        payload_json=canonical_payload,
        prev_hash=prev_hash,
        hash=event_hash,
    )
    db.add(ev)
    db.commit()
    return ev

# Usage in API routes:
@router.post("/{issue_id}/review")
async def review_issue(
    issue_id: int,
    data: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    audit_service: AuditService = Depends()
):
    # ... review logic ...
    
    audit_service.record_event(
        db,
        event_type="review_approved",
        payload={"issue_id": issue_id, "decision": data.decision},
        actor=current_user.email,
        user_id=current_user.id,
        user_email=current_user.email
    )
```

**Database Migration:**
```sql
-- Add user tracking to audit_events table
ALTER TABLE audit_events ADD COLUMN user_id INTEGER REFERENCES users(id);
ALTER TABLE audit_events ADD COLUMN user_email VARCHAR(255);
CREATE INDEX idx_audit_user ON audit_events(user_id);
```

---

## 🧪 Testing Plan

### Security Tests (NEW)

**File: `tests/backend/security/test_auth.py`**
```python
def test_unauthenticated_request_returns_401():
    with TestClient(app) as client:
        response = client.get("/api/issues")
        assert response.status_code == 401
        assert "Bearer" in response.headers["WWW-Authenticate"]

def test_invalid_token_returns_401():
    with TestClient(app) as client:
        response = client.get(
            "/api/issues",
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401

def test_viewer_cannot_review_issues():
    viewer_token = create_test_token(roles=["viewer"])
    
    with TestClient(app) as client:
        response = client.post(
            "/api/issues/1/review",
            headers={"Authorization": f"Bearer {viewer_token}"},
            json={"decision": "approve", "comment": "LGTM"}
        )
        assert response.status_code == 403

def test_reviewer_can_review_issues():
    reviewer_token = create_test_token(roles=["reviewer"])
    
    with TestClient(app) as client:
        response = client.post(
            "/api/issues/1/review",
            headers={"Authorization": f"Bearer {reviewer_token}"},
            json={"decision": "approve", "comment": "LGTM"}
        )
        assert response.status_code == 200
```

**File: `tests/backend/security/test_rate_limiting.py`**
```python
def test_rate_limit_enforced():
    with TestClient(app) as client:
        # Make 101 requests (limit is 100/min)
        for i in range(101):
            response = client.get("/api/issues")
            if i < 100:
                assert response.status_code == 200
            else:
                assert response.status_code == 429  # Too Many Requests
```

---

## 📊 Success Metrics

| Metric | Before | Target | Verification |
|--------|--------|--------|--------------|
| Authentication | ❌ None | ✅ OAuth2+JWT | POST /api/issues → 401 without token |
| Authorization | ❌ None | ✅ RBAC (3 roles) | Viewer cannot POST /review → 403 |
| TLS/HTTPS | ❌ HTTP only | ✅ HTTPS enforced | curl http://domain → 301 redirect |
| Secrets | ⚠️ .env plaintext | ✅ AWS Secrets Manager | No secrets in git history |
| Rate Limiting | ❌ None | ✅ 100 req/min | 101st request → 429 |
| Audit Logging | ⚠️ Partial | ✅ User attribution | audit_events.user_email populated |
| Security Headers | ❌ None | ✅ 6+ headers | curl -I → HSTS, CSP, X-Frame-Options |

---

## 🚀 Deployment Checklist

- [ ] Auth0 application created + configured
- [ ] Backend dependencies installed (`jose`, `slowapi`, etc.)
- [ ] Frontend dependencies installed (`@auth0/auth0-react`)
- [ ] User model + migration applied
- [ ] JWT validation tested (valid/invalid/expired tokens)
- [ ] RBAC permissions tested (all 3 roles)
- [ ] Nginx reverse proxy configured + SSL cert obtained
- [ ] AWS Secrets Manager secrets created
- [ ] IAM policies attached to ECS task role
- [ ] Rate limiting tested (429 on excess requests)
- [ ] CSRF protection tested (403 without token)
- [ ] Audit logs include user_id + user_email
- [ ] Security headers verified (curl -I https://domain)
- [ ] All tests passing (`pytest tests/backend/security/`)
- [ ] Documentation updated (README, RUNBOOK)

---

## 📞 Rollback Plan

**IF authentication breaks production:**

1. **Immediate Rollback (< 5 minutes):**
   ```bash
   git revert <commit_hash>
   docker-compose down && docker-compose up -d
   ```

2. **Temporary Bypass (emergency access):**
   ```python
   # backend/app/auth/jwt.py
   EMERGENCY_BYPASS = os.getenv("EMERGENCY_AUTH_BYPASS", "false") == "true"
   
   async def get_current_user(...):
       if EMERGENCY_BYPASS:
           # Return hardcoded admin user
           return User(id=1, email="admin@localhost", roles=["admin"])
       # ... normal auth flow
   ```

3. **Disable Auth0 (fallback to local users):**
   - Set `AUTH_PROVIDER=local` in .env
   - Use bcrypt password hashing for local accounts

---

## 🔗 Dependencies

**Python Packages:**
```bash
pip install python-jose[cryptography]==3.3.0
pip install slowapi==0.1.9
pip install fastapi-csrf-protect==0.3.2
pip install boto3==1.35.90  # For AWS Secrets Manager
```

**Frontend Packages:**
```bash
npm install @auth0/auth0-react@2.2.4
```

**Infrastructure:**
- Auth0 account (free tier)
- AWS account (for Secrets Manager)
- Domain with DNS control (for SSL/TLS)

---

**Document Owner:** Security Team  
**Last Updated:** December 25, 2025  
**Next Review:** After implementation completion
