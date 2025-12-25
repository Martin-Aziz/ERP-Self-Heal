# Environment Variables - Security Configuration

## Backend (.env in /backend)

```bash
# Database
DATABASE_URL=postgresql://user:password@db:5432/erp_self_heal

# S3/MinIO
AWS_ACCESS_KEY_ID=minioadmin
AWS_SECRET_ACCESS_KEY=minioadmin
AWS_S3_BUCKET_NAME=erp-docs
AWS_S3_ENDPOINT_URL=http://minio:9000

# Auth0 Configuration
AUTH0_DOMAIN=your-tenant.auth0.com
AUTH0_CLIENT_ID=your-client-id
AUTH0_AUDIENCE=https://your-api-identifier
EMERGENCY_AUTH_BYPASS=false  # Set to true ONLY for development

# Optional: LLM Configuration
LLM_PROVIDER=mock
OPENAI_API_KEY=sk-...  # If using OpenAI

# Application Settings
CORS_ALLOW_ORIGINS=http://localhost:3000,http://localhost:5173
CONFIDENCE_THRESHOLD=0.75
```

## Frontend (.env in /frontend)

```bash
# API Configuration
VITE_API_BASE_URL=http://localhost:8000

# Auth0 Configuration
VITE_AUTH0_DOMAIN=your-tenant.auth0.com
VITE_AUTH0_CLIENT_ID=your-frontend-client-id
VITE_AUTH0_AUDIENCE=https://your-api-identifier
```

## Auth0 Setup Instructions

### 1. Create Auth0 Account
- Sign up at https://auth0.com
- Create a new tenant (e.g., "erp-self-heal")

### 2. Create API
- Go to Applications → APIs → Create API
- Name: "ERP Self-Heal API"
- Identifier: `https://erp-self-heal-api` (use this as AUTH0_AUDIENCE)
- Signing Algorithm: RS256

### 3. Create Application
- Go to Applications → Applications → Create Application
- Name: "ERP Self-Heal Frontend"
- Type: Single Page Application
- Technology: React

### 4. Configure Application
- **Allowed Callback URLs**: `http://localhost:5173, http://localhost:3000`
- **Allowed Logout URLs**: `http://localhost:5173, http://localhost:3000`
- **Allowed Web Origins**: `http://localhost:5173, http://localhost:3000`
- **Allowed Origins (CORS)**: `http://localhost:5173, http://localhost:3000`

### 5. Add Custom Claims (Action)
Create a Login Action to add roles to JWT:

```javascript
exports.onExecutePostLogin = async (event, api) => {
  const namespace = 'https://erp-self-heal-api';
  
  // Default role assignment logic
  // In production, fetch from user_metadata or database
  const roles = event.user.app_metadata?.roles || ['viewer'];
  
  api.idToken.setCustomClaim(`${namespace}/roles`, roles);
  api.accessToken.setCustomClaim(`${namespace}/roles`, roles);
};
```

Deploy this action and add it to the Login flow.

### 6. Assign Roles to Users
- Go to User Management → Users
- Select a user → User Details → app_metadata
- Add:
```json
{
  "roles": ["admin"]
}
```

Available roles:
- **admin**: Full access (can review, export, ingest sample data)
- **reviewer**: Can review issues and export reports
- **viewer**: Read-only access

## Production Deployment

For production:

1. **Update URLs** in Auth0 Application settings to use production domain
2. **Set EMERGENCY_AUTH_BYPASS=false** (never true in production)
3. **Use AWS Secrets Manager** for sensitive values:
   - AUTH0_CLIENT_SECRET (if using M2M)
   - DATABASE_URL
   - AWS credentials
4. **Enable HTTPS** with valid SSL certificates
5. **Update CORS_ALLOW_ORIGINS** to production frontend URL only

## Testing Auth Bypass (Development Only)

For local testing without Auth0:

```bash
EMERGENCY_AUTH_BYPASS=true
```

This creates a mock user with admin role. **NEVER use in production.**

## Security Checklist

- [ ] Auth0 tenant created
- [ ] API and Application configured
- [ ] Custom claims action deployed
- [ ] Test user created with appropriate role
- [ ] Environment variables set in .env files
- [ ] EMERGENCY_AUTH_BYPASS=false in production
- [ ] HTTPS enabled in production
- [ ] CORS restricted to production domain
- [ ] Rate limiting configured
- [ ] Database migrations applied
