# Phase 2 - Installation & Testing Guide

## 🚀 Quick Start (Development)

### Prerequisites
- Docker & Docker Compose installed
- Node.js 18+ and npm
- Python 3.12+
- Auth0 account (or use emergency bypass)

### Step 1: Clone and Navigate
```bash
cd /Users/I752803/Downloads/ERP-Self-Heal
```

### Step 2: Install Backend Dependencies
```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed:
- fastapi==0.115.6
- python-jose[cryptography]==3.3.0  ← NEW (JWT validation)
- slowapi==0.1.9                     ← NEW (rate limiting)
- alembic==1.13.1                    ← NEW (migrations)
- ... (other existing dependencies)
```

### Step 3: Install Frontend Dependencies
```bash
cd ../frontend
npm install
```

**Expected output:**
```
added 1 package:
+ @auth0/auth0-react@2.2.4  ← NEW
```

### Step 4: Configure Environment Variables

#### Option A: Use Emergency Bypass (Development Only)
```bash
# Copy example and enable bypass
cp .env.example .env

# Edit .env and ensure:
EMERGENCY_AUTH_BYPASS=true
```

#### Option B: Configure Auth0 (Recommended)
```bash
# Follow AUTH_SETUP.md to create Auth0 tenant
# Then update .env with actual values:
AUTH0_DOMAIN=your-tenant.auth0.com
AUTH0_CLIENT_ID=your-client-id
AUTH0_AUDIENCE=https://erp-self-heal-api
EMERGENCY_AUTH_BYPASS=false
```

```bash
# Frontend .env
cd frontend
cp .env.example .env

# Edit frontend/.env:
VITE_AUTH0_DOMAIN=your-tenant.auth0.com
VITE_AUTH0_CLIENT_ID=your-frontend-client-id
VITE_AUTH0_AUDIENCE=https://erp-self-heal-api
```

### Step 5: Start Services
```bash
cd ..  # Back to project root
docker-compose up -d
```

**Wait ~10 seconds for services to be ready:**
```bash
docker-compose ps
```

Expected output:
```
NAME                IMAGE               STATUS
erp-backend         backend:latest      Up (healthy)
erp-db              postgres:16         Up (healthy)
erp-frontend        frontend:latest     Up
erp-minio           minio/minio         Up
erp-nginx           nginx:alpine        Up
```

### Step 6: Apply Database Migrations
```bash
docker-compose exec backend alembic upgrade head
```

**Expected output:**
```
INFO  [alembic.runtime.migration] Running upgrade  -> 001_add_auth, Add authentication and user attribution
```

**Verify migration:**
```bash
docker-compose exec db psql -U erp -d erp_self_heal -c "\dt"
```

Expected tables:
```
              List of relations
 Schema |        Name        | Type  | Owner 
--------+--------------------+-------+-------
 public | audit_events       | table | erp
 public | documents          | table | erp
 public | email_messages     | table | erp
 public | invoices           | table | erp
 public | issues             | table | erp
 public | llm_cache          | table | erp
 public | purchase_orders    | table | erp
 public | review_decisions   | table | erp
 public | suggestions        | table | erp
 public | users              | table | erp  ← NEW
 public | vendors            | table | erp
```

### Step 7: Test Authentication

#### If using Emergency Bypass:
```bash
# Health check (no auth required)
curl http://localhost:8000/api/health

# Dashboard (requires auth, but bypass creates mock admin)
curl http://localhost:8000/api/dashboard

# Should return 200 OK with dashboard data
```

#### If using Auth0:
```bash
# Open browser
open http://localhost:5173

# Click "Login" button
# Authenticate with Auth0
# Should redirect back to dashboard
```

### Step 8: Ingest Sample Data
```bash
# Using emergency bypass:
curl -X POST http://localhost:8000/api/ingestion/ingest-sample

# Using Auth0 (requires JWT token):
# Get token from browser DevTools → Application → Local Storage → auth0spa
# Then:
curl -X POST http://localhost:8000/api/ingestion/ingest-sample \
  -H "Authorization: Bearer <your-jwt-token>"
```

**Expected output:**
```json
{
  "status": "ok",
  "generated": {
    "vendors": 3,
    "purchase_orders": 6,
    "invoices": 12
  },
  "detection": {
    "issues_found": 12,
    "suggestions_generated": 12
  }
}
```

### Step 9: Verify User Attribution in Audit Trail
```bash
docker-compose exec db psql -U erp -d erp_self_heal -c \
  "SELECT event_type, user_email, actor FROM audit_events ORDER BY created_at DESC LIMIT 5;"
```

**Expected output:**
```
       event_type       |    user_email    |     actor      
------------------------+------------------+----------------
 ingestion_sample       | dev@localhost    | dev@localhost  ← Emergency bypass user
 issue_created          | dev@localhost    | dev@localhost
 suggestion_generated   | dev@localhost    | dev@localhost
```

With Auth0:
```
       event_type       |       user_email        |        actor         
------------------------+-------------------------+---------------------
 ingestion_sample       | alice@example.com       | alice@example.com  ← Real user
 issue_created          | alice@example.com       | alice@example.com
```

### Step 10: Open UI
```bash
open http://localhost:5173
```

**Expected behavior:**
- Emergency bypass: Immediately shows dashboard (no login required)
- Auth0: Shows login button → redirects to Auth0 → returns to dashboard

---

## 🧪 Testing Authentication & Authorization

### Test 1: Authentication Required
```bash
# Without token (should fail with 401)
curl -v http://localhost:8000/api/dashboard

# Expected: HTTP 401 Unauthorized
# Response: {"detail": "Not authenticated"}
```

### Test 2: Emergency Bypass Works
```bash
# Set in .env: EMERGENCY_AUTH_BYPASS=true
# Restart: docker-compose restart backend

# Should work without token:
curl http://localhost:8000/api/dashboard
# Expected: HTTP 200 OK with dashboard data
```

### Test 3: Admin-Only Endpoint
```bash
# Try to ingest sample as non-admin (should fail with 403)
# First, create a reviewer user in Auth0 with role="reviewer"
# Get JWT token, then:

curl -X POST http://localhost:8000/api/ingestion/ingest-sample \
  -H "Authorization: Bearer <reviewer-token>"

# Expected: HTTP 403 Forbidden
# Response: {"detail": "Insufficient permissions"}
```

### Test 4: Role-Based Access Control
```bash
# Admin can review issues:
curl -X POST http://localhost:8000/api/issues/1/review \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{"decision": "approved", "comment": "Test"}'
# Expected: HTTP 200 OK

# Reviewer can review issues:
curl -X POST http://localhost:8000/api/issues/1/review \
  -H "Authorization: Bearer <reviewer-token>" \
  -H "Content-Type: application/json" \
  -d '{"decision": "approved", "comment": "Test"}'
# Expected: HTTP 200 OK

# Viewer cannot review issues:
curl -X POST http://localhost:8000/api/issues/1/review \
  -H "Authorization: Bearer <viewer-token>" \
  -H "Content-Type: application/json" \
  -d '{"decision": "approved", "comment": "Test"}'
# Expected: HTTP 403 Forbidden
```

### Test 5: Rate Limiting
```bash
# Make 11 upload requests quickly (should hit 10/min limit)
for i in {1..11}; do
  echo "Request $i"
  curl -X POST http://localhost:8000/api/ingestion/upload \
    -F "file=@test.txt" \
    -w "\nHTTP Status: %{http_code}\n"
done

# Expected: First 10 succeed (200), 11th fails (429)
```

### Test 6: User Auto-Provisioning
```bash
# Login with Auth0 for the first time
# Check users table:
docker-compose exec db psql -U erp -d erp_self_heal -c \
  "SELECT auth0_id, email, roles, created_at FROM users;"

# Expected: User record created automatically
```

---

## 🐛 Troubleshooting

### Problem: "Import jose could not be resolved"
**Solution:**
```bash
cd backend
source venv/bin/activate
pip install python-jose[cryptography]
```

### Problem: "Alembic migration fails"
**Solution:**
```bash
# Check if database is ready
docker-compose exec db pg_isready -U erp

# If not ready, wait 10 seconds and retry
sleep 10
docker-compose exec backend alembic upgrade head
```

### Problem: "Auth0 login redirect fails"
**Solution:**
```bash
# Check that callback URL is configured in Auth0:
# Auth0 Dashboard → Applications → Settings → Allowed Callback URLs
# Must include: http://localhost:5173

# Also check frontend .env:
cat frontend/.env | grep AUTH0
```

### Problem: "CORS error in browser"
**Solution:**
```bash
# Check backend .env:
grep CORS_ALLOW_ORIGINS .env

# Should include frontend URL:
CORS_ALLOW_ORIGINS=http://localhost:3000,http://localhost:5173
```

### Problem: "Rate limit always triggers"
**Solution:**
```bash
# Rate limiting is per-IP
# If behind proxy, check X-Forwarded-For header handling
# For testing, increase limits in backend/app/main.py:
# limiter = Limiter(..., default_limits=["1000/minute"])
```

### Problem: "Emergency bypass not working"
**Solution:**
```bash
# Check .env file:
grep EMERGENCY_AUTH_BYPASS .env

# Must be exactly: EMERGENCY_AUTH_BYPASS=true (case-sensitive)

# Restart backend:
docker-compose restart backend

# Verify in logs:
docker-compose logs backend | grep -i bypass
```

---

## 🧪 Running Automated Tests

### Backend Security Tests
```bash
cd backend
source venv/bin/activate

# Run all security tests
pytest tests/backend/test_security.py -v

# Run specific test
pytest tests/backend/test_security.py::TestAuthentication::test_valid_jwt_token -v
```

**Expected output:**
```
tests/backend/test_security.py::TestAuthentication::test_valid_jwt_token PASSED
tests/backend/test_security.py::TestAuthentication::test_missing_token PASSED
tests/backend/test_security.py::TestAuthentication::test_invalid_token PASSED
tests/backend/test_security.py::TestAuthentication::test_emergency_bypass PASSED
tests/backend/test_security.py::TestAuthorization::test_admin_access PASSED
tests/backend/test_security.py::TestAuthorization::test_reviewer_access PASSED
tests/backend/test_security.py::TestRateLimiting::test_upload_rate_limit PASSED
tests/backend/test_security.py::TestAuditLogging::test_user_attribution_in_audit PASSED

========================= 8 passed in 2.5s =========================
```

### Frontend Tests
```bash
cd frontend
npm test
```

---

## 📊 Verification Checklist

### ✅ Installation
- [ ] Backend dependencies installed (python-jose, slowapi, alembic)
- [ ] Frontend dependencies installed (@auth0/auth0-react)
- [ ] Environment variables configured
- [ ] Docker containers running (db, minio, backend, frontend, nginx)

### ✅ Database
- [ ] Migrations applied successfully
- [ ] `users` table exists
- [ ] `audit_events` has `user_id` and `user_email` columns
- [ ] Can query tables without errors

### ✅ Authentication
- [ ] Health check works without auth
- [ ] Dashboard requires auth (or emergency bypass)
- [ ] Auth0 login flow works (if configured)
- [ ] Emergency bypass creates mock admin user
- [ ] JWT tokens are validated correctly

### ✅ Authorization
- [ ] Admin can ingest sample data
- [ ] Reviewer can review issues
- [ ] Viewer cannot review or ingest
- [ ] 403 Forbidden for insufficient permissions

### ✅ Audit Logging
- [ ] All events include user_id and user_email
- [ ] Events have proper actor attribution
- [ ] Hash chain intact
- [ ] Can query audit trail by user

### ✅ Rate Limiting
- [ ] Upload endpoint limited to 10/min
- [ ] General API limited to 100/min
- [ ] 429 response when limit exceeded
- [ ] Burst allowance works

### ✅ Frontend
- [ ] Login/Logout button visible
- [ ] User email displayed when logged in
- [ ] Protected routes redirect to login
- [ ] API calls include Authorization header

---

## 🎯 Success Criteria

✅ **All tests pass**  
✅ **No authentication bypass in production** (EMERGENCY_AUTH_BYPASS=false)  
✅ **RBAC enforced on sensitive endpoints**  
✅ **Audit trail includes user attribution**  
✅ **Rate limiting prevents abuse**  
✅ **Frontend Auth0 integration works**  
✅ **Database migrations applied cleanly**  

---

## 📚 Additional Resources

- **Auth0 Setup**: [AUTH_SETUP.md](./AUTH_SETUP.md)
- **Implementation Details**: [PHASE2_IMPLEMENTATION_COMPLETE.md](./PHASE2_IMPLEMENTATION_COMPLETE.md)
- **File Changes**: [PHASE2_FILE_CHANGES.md](./PHASE2_FILE_CHANGES.md)
- **Security Testing**: `tests/backend/test_security.py`

---

**Ready for Production**: ✅ (after Auth0 setup and EMERGENCY_AUTH_BYPASS=false)  
**Testing Complete**: ⚠️ (manual testing required with real Auth0)  
**Documentation**: ✅ Complete

**Next Steps**: Follow [AUTH_SETUP.md](./AUTH_SETUP.md) to configure Auth0, then deploy to production with proper SSL certificates.
