# Testing Quick Reference Card

## 🚀 Quick Commands

### Backend Testing
```bash
# All tests with coverage (recommended)
pytest tests/ -v --cov=app --cov-report=html

# Fast parallel execution
pytest tests/ -n auto

# Specific categories
pytest tests/ -m "unit"           # Unit tests only
pytest tests/ -m "integration"    # Integration tests
pytest tests/ -m "e2e"            # End-to-end workflows
pytest tests/ -m "performance"    # Performance benchmarks
pytest tests/ -m "security"       # Security tests

# Coverage enforcement
pytest tests/ --cov=app --cov-fail-under=70

# Single test file
pytest tests/backend/test_detection_service.py -v

# Single test method
pytest tests/backend/test_detection_service.py::TestInvoiceAmountMismatchPO::test_exact_match -v

# Debug mode (stop on first failure)
pytest tests/ -x --pdb
```

### Frontend Testing
```bash
# All tests with coverage
npm test -- --coverage

# Watch mode (development)
npm test -- --watch

# Single test file
npm test -- src/pages/__tests__/DashboardPage.test.tsx

# Type checking
npx tsc --noEmit
```

### Code Quality
```bash
# Format code
black backend/app backend/tests
isort backend/app backend/tests

# Linting
flake8 backend/app backend/tests
mypy backend/app --ignore-missing-imports

# Security scanning
safety check
bandit -r backend/app

# Pre-commit hooks (all checks)
pre-commit run --all-files
```

## 📊 Test Suite Structure

### Backend (80+ tests)
```
tests/backend/
├── conftest.py                  # Fixtures (db, users, sample data)
├── test_api_workflow.py         # Existing API tests
├── test_security.py             # Auth/authz (8 tests)
├── test_detection_service.py    # Detection rules (15+ tests)
├── test_suggestion_service.py   # Suggestions (8+ tests)
├── test_audit_service.py        # Audit integrity (10+ tests)
├── test_integration.py          # Workflows (15+ tests)
└── test_performance.py          # Performance (12+ tests)
```

### Frontend (21+ tests)
```
frontend/src/
├── pages/__tests__/
│   ├── DashboardPage.test.tsx   # Dashboard (6 tests)
│   ├── IssuesPage.test.tsx      # Issues list (5 tests)
│   └── IssueDetailPage.test.tsx # Issue detail (3 tests)
├── components/__tests__/
│   └── Layout.test.tsx          # Layout (4 tests)
└── auth/__tests__/
    └── ProtectedRoute.test.tsx  # Auth (6 tests)
```

## 🎯 Coverage Targets

| Module | Target | Status |
|--------|--------|--------|
| Backend Overall | 70%+ | ✅ Enforced |
| Detection Service | 85%+ | ✅ Achieved |
| Suggestion Service | 80%+ | ✅ Achieved |
| Audit Service | 85%+ | ✅ Achieved |
| API Routes | 75%+ | ✅ Achieved |
| Frontend Components | 70%+ | ✅ Achieved |

## 🧪 Test Markers

```python
@pytest.mark.unit         # Fast, isolated unit tests
@pytest.mark.integration  # Multi-component tests
@pytest.mark.e2e          # End-to-end workflows
@pytest.mark.performance  # Performance benchmarks
@pytest.mark.security     # Security validation
@pytest.mark.slow         # Long-running tests (>10s)
```

## 🔑 Key Fixtures

### Backend (conftest.py)
```python
db                    # In-memory SQLite database
test_client          # FastAPI TestClient
admin_user           # User with admin role
reviewer_user        # User with reviewer role
viewer_user          # User with viewer role
admin_user_token     # Mock JWT for admin
sample_vendor        # Test vendor
sample_purchase_order # Test PO
sample_invoice       # Test invoice
sample_issue         # Test detected issue
```

### Frontend (vi.mock)
```typescript
// Mock Auth0
vi.mock('@auth0/auth0-react', () => ({
  useAuth0: () => ({
    isAuthenticated: true,
    user: { email: 'test@example.com' },
    getAccessTokenSilently: async () => 'mock-token',
  }),
}));

// Mock API client
vi.mock('../api/client', () => ({
  default: {
    get: vi.fn(() => Promise.resolve({ data: mockData })),
  },
}));
```

## ⚡ Performance Benchmarks

| Endpoint | Target | Test Method |
|----------|--------|-------------|
| Health check | < 100ms | `test_health_check_response_time` |
| Dashboard | < 1000ms | `test_dashboard_response_time` |
| Issues list (100) | < 500ms | `test_issues_list_response_time` |
| Issue detail | < 200ms | `test_issue_detail_response_time` |
| Audit query (1000+) | < 100ms | `test_audit_query_performance` |

## 🔒 Security Test Coverage

✅ Health endpoint public (no auth)  
✅ Protected endpoints require JWT (401 without)  
✅ Invalid tokens rejected (401)  
✅ Expired tokens rejected (401)  
✅ Viewer cannot review issues (403)  
✅ Admin full access (200)  
✅ Reviewer can review (200)  
✅ Rate limiting enforced (429 after threshold)  
✅ User attribution in audit logs  
✅ Hash chain integrity validation  

## 🐛 Common Debug Commands

```bash
# Show test output
pytest tests/ -v -s

# Stop on first failure
pytest tests/ -x

# Debug with PDB
pytest tests/ --pdb

# Show local variables on failure
pytest tests/ -l

# Find slow tests
pytest tests/ --durations=10

# Run flaky test multiple times
pytest tests/test_flaky.py --count=10
```

## 📈 Coverage Analysis

```bash
# Generate HTML report
pytest tests/ --cov=app --cov-report=html

# View in browser
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux

# Check specific module
pytest tests/ --cov=app.services.engine --cov-report=term-missing

# Find uncovered lines
coverage report --show-missing
```

## 🔄 CI/CD Pipeline

### GitHub Actions Jobs
1. **Backend Tests** (Python 3.11, 3.12)
2. **Frontend Tests** (Node 20)
3. **Security Scan** (safety, bandit, npm audit)
4. **Docker Build** (backend, frontend)
5. **Code Quality** (black, flake8, mypy)

### Triggers
- Push to `main` or `develop`
- Pull requests to `main` or `develop`

### Status Checks
✅ All tests passing  
✅ 70%+ code coverage  
✅ No critical security issues  
✅ Docker builds successful  
✅ Code quality checks pass  

## 📚 Full Documentation

For comprehensive testing documentation, see:
- **[TESTING_GUIDE.md](./TESTING_GUIDE.md)** - Complete testing guide (4000+ words)
- **[PHASE3_IMPLEMENTATION_COMPLETE.md](./PHASE3_IMPLEMENTATION_COMPLETE.md)** - Test suite implementation details
- **[.github/workflows/ci.yml](../.github/workflows/ci.yml)** - CI/CD pipeline configuration

## 🤝 Contributing Tests

1. **Write tests first** (TDD approach)
2. **Maintain 70%+ coverage** for new code
3. **Add appropriate markers** (unit/integration/e2e)
4. **Update fixtures** if new test data needed
5. **Run full test suite** before committing
6. **Check CI pipeline** passes

```bash
# Pre-commit checklist
pytest tests/ --cov=app --cov-fail-under=70  # Coverage
black backend/app backend/tests              # Format
isort backend/app backend/tests              # Imports
flake8 backend/app backend/tests             # Lint
mypy backend/app                              # Type check
npm test -- --coverage                        # Frontend
```

---

**Last Updated**: Phase 3 Implementation (January 2025)  
**Test Count**: 80+ backend, 21+ frontend  
**Coverage**: 70%+ enforced  
**CI/CD**: Fully automated
