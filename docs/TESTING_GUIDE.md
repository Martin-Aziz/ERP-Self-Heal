# Testing Guide - ERP Self-Heal MVP

## 📋 Overview

This document provides comprehensive guidance for running, understanding, and contributing to the ERP Self-Heal MVP test suite. We maintain 70%+ code coverage with unit, integration, E2E, and performance tests across both backend and frontend.

## 🎯 Testing Philosophy

- **Unit Tests**: Test individual components in isolation with mocked dependencies
- **Integration Tests**: Test interactions between multiple services/components
- **E2E Tests**: Test complete user workflows from API request to response
- **Performance Tests**: Validate response times, scalability, and resource usage
- **Security Tests**: Verify authentication, authorization, and security controls

## 🚀 Quick Start

### Backend Testing

```bash
# Install test dependencies
cd backend
pip install pytest pytest-cov pytest-xdist pytest-timeout pytest-mock pytest-asyncio

# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=app --cov-report=html --cov-report=term-missing

# Run specific test categories
pytest tests/ -m "unit"           # Unit tests only
pytest tests/ -m "integration"    # Integration tests only
pytest tests/ -m "e2e"            # E2E tests only
pytest tests/ -m "performance"    # Performance tests only
pytest tests/ -m "security"       # Security tests only

# Run tests in parallel (faster)
pytest tests/ -n auto

# Run with strict coverage threshold (70%)
pytest tests/ --cov=app --cov-fail-under=70

# Run specific test file
pytest tests/backend/test_detection_service.py -v

# Run specific test method
pytest tests/backend/test_detection_service.py::TestInvoiceAmountMismatchPO::test_exact_match -v
```

### Frontend Testing

```bash
# Install test dependencies
cd frontend
npm install

# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run in watch mode (development)
npm test -- --watch

# Run specific test file
npm test -- src/pages/__tests__/DashboardPage.test.tsx

# Type checking
npx tsc --noEmit
```

## 📊 Coverage Requirements

### Backend Coverage Targets
- **Overall**: 70% minimum (enforced in CI)
- **Critical Services**: 80%+ (detection_service, suggestion_service, audit_service)
- **API Routes**: 75%+ (all authenticated endpoints)
- **Models**: 60%+ (SQLAlchemy models with relationships)

### Frontend Coverage Targets
- **Components**: 70%+ (React components with user interactions)
- **Pages**: 65%+ (page-level components with routing)
- **Services**: 80%+ (API client, auth utilities)

### Generating Coverage Reports

```bash
# Backend - Multiple formats
cd backend
pytest tests/ --cov=app --cov-report=html --cov-report=xml --cov-report=term-missing

# View HTML report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux

# Frontend
cd frontend
npm test -- --coverage
open coverage/lcov-report/index.html  # macOS
```

## 🧪 Test Structure

### Backend Test Organization

```
tests/backend/
├── conftest.py                    # Shared fixtures and configuration
├── test_api_workflow.py           # Existing API integration tests
├── test_security.py               # Authentication/authorization tests
├── test_detection_service.py      # Detection engine unit tests
├── test_suggestion_service.py     # Suggestion generation unit tests
├── test_audit_service.py          # Audit trail integrity tests
├── test_integration.py            # Multi-service integration tests
└── test_performance.py            # Performance and load tests
```

### Frontend Test Organization

```
frontend/src/
├── pages/__tests__/
│   ├── DashboardPage.test.tsx
│   ├── IssuesPage.test.tsx
│   └── IssueDetailPage.test.tsx
├── components/__tests__/
│   └── Layout.test.tsx
├── auth/__tests__/
│   └── ProtectedRoute.test.tsx
└── api/__tests__/
    └── client.test.tsx
```

## 🎭 Test Fixtures & Mocks

### Backend Fixtures (conftest.py)

```python
# Database fixture (in-memory SQLite)
@pytest.fixture
def db():
    """Provides clean database session for each test"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()

# User fixtures with roles
@pytest.fixture
def admin_user(db):
    """Admin user with full permissions"""
    user = User(
        auth0_id="auth0|admin123",
        email="admin@example.com",
        roles=["admin"]
    )
    db.add(user)
    db.commit()
    return user

# Mock JWT tokens
@pytest.fixture
def admin_user_token(admin_user):
    """Mock JWT token for admin user (emergency bypass)"""
    return {
        "sub": admin_user.auth0_id,
        "email": admin_user.email,
        "https://erp-self-heal-api/roles": ["admin"]
    }

# Sample data fixtures
@pytest.fixture
def sample_vendor(db):
    """Sample vendor for testing"""
    vendor = Vendor(name="ACME Corp", vendor_code="ACME001")
    db.add(vendor)
    db.commit()
    return vendor
```

### Frontend Mocks (vi.mock)

```typescript
// Mock Auth0 hook
vi.mock('@auth0/auth0-react', () => ({
  useAuth0: vi.fn(() => ({
    isAuthenticated: true,
    isLoading: false,
    user: {
      email: 'test@example.com',
      'https://erp-self-heal-api/roles': ['admin'],
    },
    loginWithRedirect: vi.fn(),
    logout: vi.fn(),
    getAccessTokenSilently: vi.fn(() => Promise.resolve('mock-token')),
  })),
}));

// Mock API client
vi.mock('../api/client', () => ({
  default: {
    get: vi.fn(() => Promise.resolve({ data: mockData })),
    post: vi.fn(() => Promise.resolve({ data: mockResponse })),
  },
}));
```

## 📝 Test Markers

Tests are categorized using pytest markers for selective execution:

```python
@pytest.mark.unit
def test_individual_component():
    """Unit test - fast, isolated"""
    pass

@pytest.mark.integration
def test_service_interaction():
    """Integration test - multiple components"""
    pass

@pytest.mark.e2e
def test_complete_workflow():
    """E2E test - full user journey"""
    pass

@pytest.mark.performance
def test_response_time():
    """Performance test - timing-sensitive"""
    pass

@pytest.mark.security
def test_authentication():
    """Security test - auth/authz validation"""
    pass

@pytest.mark.slow
def test_long_running():
    """Slow test - uses @pytest.mark.timeout(60)"""
    pass
```

## 🔒 Testing Authentication

### Backend (Emergency Bypass)

For testing, we use emergency auth bypass to avoid Auth0 dependencies:

```python
# Environment variable in tests
os.environ["EMERGENCY_AUTH_BYPASS"] = "true"

# Mock JWT payload in fixtures
def admin_user_token(admin_user):
    return {
        "sub": admin_user.auth0_id,
        "email": admin_user.email,
        "https://erp-self-heal-api/roles": ["admin"]
    }

# Use in tests
def test_protected_endpoint(client, admin_user_token):
    response = client.get(
        "/api/issues",
        headers={"Authorization": f"Bearer mock-token"}
    )
    assert response.status_code == 200
```

### Frontend (Auth0 Mock)

```typescript
// Mock authenticated state
vi.mock('@auth0/auth0-react', () => ({
  useAuth0: () => ({
    isAuthenticated: true,
    user: { email: 'test@example.com' },
    getAccessTokenSilently: async () => 'mock-token',
  }),
}));
```

## ⚡ Performance Test Benchmarks

### Response Time Targets

| Endpoint | Target | Test Marker |
|----------|--------|-------------|
| Health check | < 100ms | `test_health_check_response_time` |
| Dashboard KPIs | < 1000ms | `test_dashboard_response_time` |
| Issues list (100 records) | < 500ms | `test_issues_list_response_time` |
| Issue detail | < 200ms | `test_issue_detail_response_time` |
| Audit query (1000+ events) | < 100ms | `test_audit_query_performance` |

### Load Testing

```python
@pytest.mark.performance
def test_concurrent_dashboard_requests(client):
    """10 concurrent requests should complete < 2 seconds"""
    import concurrent.futures
    
    start_time = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(client.get, "/api/dashboard") for _ in range(10)]
        results = [f.result() for f in futures]
    
    elapsed = time.time() - start_time
    assert elapsed < 2.0
    assert all(r.status_code == 200 for r in results)
```

## 🐛 Debugging Tests

### Running Individual Tests

```bash
# Run single test with verbose output
pytest tests/backend/test_detection_service.py::TestInvoiceAmountMismatchPO::test_exact_match -v -s

# Run with print statements visible
pytest tests/ -v -s

# Run with debugger on failure
pytest tests/ --pdb

# Stop on first failure
pytest tests/ -x

# Show local variables on failure
pytest tests/ -l
```

### Common Issues

**Issue**: `ModuleNotFoundError: No module named 'app'`
```bash
# Solution: Run pytest from backend/ directory
cd backend
pytest tests/
```

**Issue**: Database fixtures not cleaning up
```python
# Solution: Ensure fixtures use function scope
@pytest.fixture(scope="function")
def db():
    # ...
    yield session
    session.rollback()  # Clean up
    session.close()
```

**Issue**: Frontend tests failing with Auth0 errors
```typescript
// Solution: Ensure vi.mock is before imports
vi.mock('@auth0/auth0-react', () => ({
  useAuth0: () => ({ isAuthenticated: true }),
}));

import { render } from '@testing-library/react';
```

## 🔄 CI/CD Integration

### GitHub Actions Workflow

Tests run automatically on push/PR:

```yaml
# .github/workflows/ci.yml
- Backend tests (Python 3.11, 3.12)
- Frontend tests (Node 20)
- Coverage reporting (Codecov)
- Security scanning (safety, bandit, npm audit)
- Docker build validation
- Code quality checks (black, flake8, mypy)
```

### Pre-commit Hooks

```bash
# Install pre-commit hooks
pip install pre-commit
pre-commit install

# Run manually on all files
pre-commit run --all-files

# Skip hooks for emergency commits
git commit --no-verify
```

## 📈 Coverage Analysis

### Identifying Coverage Gaps

```bash
# Generate coverage report
pytest tests/ --cov=app --cov-report=html

# Find uncovered lines
grep -A 5 "Missing" htmlcov/index.html

# Check specific module coverage
pytest tests/ --cov=app.services.engine --cov-report=term-missing
```

### Adding Tests for Uncovered Code

1. **Identify uncovered code** in HTML report
2. **Determine test type** (unit vs integration)
3. **Create test fixture** if needed
4. **Write test cases** covering edge cases
5. **Verify coverage increase**

```python
# Example: Adding test for uncovered branch
def test_detection_with_null_amount(db, sample_invoice):
    """Test detection handles null amounts gracefully"""
    sample_invoice.total_amount = None
    db.commit()
    
    issues = detection_service.detect_issues(db)
    assert len(issues) == 0  # Should skip null amounts
```

## 🎓 Best Practices

### Test Writing Guidelines

1. **Arrange-Act-Assert (AAA)** pattern
```python
def test_invoice_detection():
    # Arrange
    invoice = create_sample_invoice(amount=100)
    po = create_sample_po(amount=120)
    
    # Act
    issues = detect_amount_mismatch(invoice, po)
    
    # Assert
    assert len(issues) == 1
    assert issues[0].issue_type == "invoice_amount_mismatch_po"
```

2. **Descriptive test names**
```python
# Good
def test_duplicate_invoice_detection_matches_same_invoice_number():
    pass

# Bad
def test_duplicates():
    pass
```

3. **One assertion concept per test**
```python
# Good
def test_admin_can_review_issues():
    assert response.status_code == 200

def test_viewer_cannot_review_issues():
    assert response.status_code == 403

# Bad
def test_rbac():
    assert admin_response.status_code == 200
    assert viewer_response.status_code == 403
    assert reviewer_response.status_code == 200
```

4. **Use fixtures for test data**
```python
# Good
def test_detection(db, sample_invoice, sample_po):
    issues = detect(db)
    assert len(issues) > 0

# Bad
def test_detection(db):
    invoice = Invoice(...)  # Setup repeated in every test
    po = PurchaseOrder(...)
    db.add_all([invoice, po])
    db.commit()
```

### Frontend Testing Guidelines

1. **Test user behavior, not implementation**
```typescript
// Good
test('displays loading spinner while fetching data', () => {
  render(<DashboardPage />);
  expect(screen.getByRole('progressbar')).toBeInTheDocument();
});

// Bad
test('sets isLoading to true', () => {
  const { rerender } = render(<DashboardPage />);
  expect(component.state.isLoading).toBe(true);
});
```

2. **Use user-centric queries**
```typescript
// Good
screen.getByRole('button', { name: /submit/i })
screen.getByLabelText(/email/i)
screen.getByText(/welcome/i)

// Bad
screen.getByTestId('submit-btn')
document.querySelector('.btn-submit')
```

3. **Mock external dependencies**
```typescript
// Mock API calls, not internal functions
vi.mock('../api/client');

// Mock Auth0, not authentication logic
vi.mock('@auth0/auth0-react');
```

## 🔧 Troubleshooting

### Slow Tests

```bash
# Identify slow tests
pytest tests/ --durations=10

# Run only fast tests
pytest tests/ -m "not slow"

# Parallelize test execution
pytest tests/ -n auto
```

### Flaky Tests

```bash
# Run test multiple times to verify flakiness
pytest tests/test_flaky.py --count=10

# Add retry decorator for inherently flaky tests
@pytest.mark.flaky(reruns=3)
def test_external_api():
    pass
```

### Memory Issues

```bash
# Run with memory profiling
pip install pytest-memprof
pytest tests/ --memprof

# Check for memory leaks in fixtures
@pytest.fixture
def resource():
    obj = create_large_object()
    yield obj
    obj.cleanup()  # Ensure cleanup
```

## 📚 Additional Resources

- [pytest documentation](https://docs.pytest.org/)
- [Testing Library](https://testing-library.com/docs/react-testing-library/intro/)
- [Vitest documentation](https://vitest.dev/)
- [FastAPI testing guide](https://fastapi.tiangolo.com/tutorial/testing/)
- [SQLAlchemy testing recipes](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites)

## 🤝 Contributing

When adding new features:

1. **Write tests first** (TDD approach)
2. **Maintain 70%+ coverage** for new code
3. **Add appropriate markers** (unit/integration/e2e)
4. **Update fixtures** if new test data needed
5. **Run full test suite** before committing
6. **Check CI pipeline** passes

```bash
# Pre-commit checklist
pytest tests/ --cov=app --cov-fail-under=70  # Coverage check
black backend/app backend/tests                # Format code
isort backend/app backend/tests                # Sort imports
flake8 backend/app backend/tests               # Lint code
mypy backend/app                                # Type check
npm test -- --coverage                          # Frontend tests
```

---

**Last Updated**: Phase 3 Implementation (Testing & Quality Assurance)
**Maintainer**: ERP Self-Heal Development Team
**Coverage Status**: 70%+ (enforced in CI/CD)
