# Sprint 3 Integration Tests

This directory contains end-to-end integration tests for Sprint 3: Variable System & LLM Integration.

## Overview

The integration tests verify the complete flow of Sprint 3 features:

1. **API Key Management**: Create, test, update, delete API keys
2. **Variable System**: Extract, inject, and validate variables
3. **Prompt Execution**: Run prompts with variables and stream responses
4. **Run History**: Save, query, and filter run history
5. **Error Handling**: Test retry logic and user-friendly error messages
6. **Cost Calculation**: Verify token usage and cost tracking

## Running Tests

### Prerequisites

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Set up test database
export DATABASE_URL="postgresql://user:pass@localhost:5432/test_db"
export ENCRYPTION_KEY="<your-test-fernet-key>"

# Run migrations
alembic upgrade head
```

### Run All Tests

```bash
# Run all integration tests
pytest tests/integration/test_sprint3_e2e.py -v

# Run with coverage
pytest tests/integration/test_sprint3_e2e.py --cov=app --cov-report=html

# Run specific test
pytest tests/integration/test_sprint3_e2e.py::TestSprint3EndToEnd::test_full_flow_create_api_key_run_prompt_view_history -v
```

### Test Configuration

Tests use mocked LLM provider APIs to avoid:
- Real API costs
- Rate limits
- Network dependencies

The following are mocked:
- OpenAI API calls
- Anthropic API calls
- Google Generative AI calls

## Test Structure

### `test_sprint3_e2e.py`

Main test file containing:

- **`test_full_flow_create_api_key_run_prompt_view_history`**: Complete user journey from API key creation to viewing run history
- **`test_variable_validation_missing_values`**: Variable validation errors
- **`test_invalid_api_key_error_handling`**: Invalid API key handling
- **`test_streaming_response_format`**: SSE event format verification
- **`test_cost_calculation_accuracy`**: Cost calculation for different models
- **`test_retry_logic_on_rate_limit`**: Retry logic for transient errors
- **`test_run_history_filtering`**: Run history filter functionality
- **`test_api_key_masking`**: API key masking in responses
- **`test_multiple_providers`**: All three providers work correctly

## Requirements Tested

Each test maps to specific Sprint 3 requirements:

| Test | Requirements |
|------|-------------|
| `test_full_flow_*` | All Sprint 3 requirements |
| `test_variable_validation_*` | 1.3 Variable Validation |
| `test_invalid_api_key_*` | 10.1, 10.3 Error Handling |
| `test_streaming_response_*` | 3.2 Streaming Format |
| `test_cost_calculation_*` | 9.1, 9.2 Cost Tracking |
| `test_retry_logic_*` | 10.1, 10.2 Retry Strategy |
| `test_run_history_*` | 8.1, 8.2 Run History |
| `test_api_key_masking` | 4.2 API Key Security |
| `test_multiple_providers` | 2.2, 2.3, 2.4 Providers |

## Troubleshooting

### Database Connection Issues

If tests fail with database errors:

```bash
# Check database is running
psql $DATABASE_URL -c "SELECT 1"

# Reset test database
dropdb test_db
createdb test_db
alembic upgrade head
```

### Mock Issues

If mocks aren't working:

```bash
# Verify mock paths match your code structure
# Update mock paths in test file if needed
```

### Timeout Issues

Some tests have timeouts for streaming operations. Increase if needed:

```python
await page.waitForSelector('text=Completed', { timeout: 30000 })  # 30 seconds
```

## Coverage Goals

Target coverage for Sprint 3 code: **80%+**

To generate coverage report:

```bash
pytest tests/integration/ --cov=app --cov-report=html
open htmlcov/index.html
```

## CI/CD Integration

These tests run automatically on:
- Pull requests to `main` branch
- Commits to `main` branch

CI configuration: `.github/workflows/backend-tests.yml`

## Adding New Tests

When adding new Sprint 3 features:

1. Create test function with descriptive name
2. Add docstring with requirements reference
3. Use appropriate fixtures (`client`, `auth_headers`, etc.)
4. Mock external API calls
5. Verify both success and error cases
6. Update this README

Example:

```python
@pytest.mark.asyncio
async def test_new_feature(self, client, auth_headers):
    """
    Test description.

    Requirements: X.Y Feature Name
    """
    # Test implementation
    pass
```

## Related Documentation

- [Sprint 3 Requirements](../../.claude/specs/sprint-3-variable-llm-integration/requirements.md)
- [Sprint 3 Design](../../.claude/specs/sprint-3-variable-llm-integration/design.md)
- [Sprint 3 Tasks](../../.claude/specs/sprint-3-variable-llm-integration/tasks.md)
