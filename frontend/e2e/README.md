# Sprint 3 E2E Tests (Playwright)

This directory contains end-to-end Playwright tests for Sprint 3: Variable System & LLM Integration.

## Overview

The E2E tests verify the complete user journey through the application:

1. **User Authentication**: Login flow
2. **API Key Management**: Add, test, set default, delete keys
3. **Prompt Creation**: Create prompts with variables
4. **Variable Form**: Auto-generated variable inputs
5. **Streaming Execution**: Real-time response streaming
6. **Run History**: View, filter, and re-run prompts
7. **Error Handling**: User-friendly error messages
8. **Responsive Design**: Mobile and desktop layouts

## Running Tests

### Prerequisites

```bash
# Install dependencies
cd frontend
npm install

# Install Playwright browsers
npx playwright install
```

### Run All Tests

```bash
# Run all E2E tests (headless)
npm run test:e2e

# Run with UI (interactive mode)
npm run test:e2e:ui

# Run in headed mode (see browser)
npm run test:e2e:headed

# Debug mode (step through tests)
npm run test:e2e:debug

# Run specific test file
npx playwright test e2e/sprint3-e2e.spec.ts

# Run specific test
npx playwright test -g "Full flow: Add API key"
```

### Run on Specific Browser

```bash
# Chrome only
npx playwright test --project=chromium

# Firefox only
npx playwright test --project=firefox

# Safari only
npx playwright test --project=webkit

# Mobile
npx playwright test --project="Mobile Chrome"
```

### Generate Test Report

```bash
# After running tests
npx playwright show-report
```

## Test Structure

### `sprint3-e2e.spec.ts`

Main test suite containing:

#### Complete User Flow Tests

- **Full flow test**: End-to-end journey from login to viewing run history
- **Variable validation**: Missing variables show errors
- **API key management**: Test connection, set default, delete
- **Streaming output**: Real-time display verification
- **Run history filters**: Filter by status, date, prompt
- **Error handling**: User-friendly error messages
- **Cost calculation**: Verify cost and token display
- **Re-run from history**: Pre-populated variables
- **Multiple providers**: All three providers work
- **Responsive design**: Mobile viewport testing
- **Keyboard navigation**: Accessibility testing

#### Edge Case Tests

- **Very long prompts**: Handle large content
- **Special characters**: Proper escaping in variables

## Test Helpers

Helper functions are available in `e2e/helpers/test-utils.ts`:

```typescript
// Login
await login(page, email, password);

// Add API key
await addAPIKey(page, 'openai', 'My Key', 'sk-test-key', true);

// Create prompt
await createPrompt(page, 'Test Prompt', 'Hello {{name}}');

// Run prompt
await runPrompt(page, { name: 'World' });

// Wait for streaming
await waitForStreamingComplete(page);

// Mock API responses
await mockAPIResponse(page, '/api/runs', { runs: [] });
await mockSSEStream(page, '/api/runs/*', ['chunk1', 'chunk2']);
```

## Requirements Tested

Each test maps to specific Sprint 3 requirements:

| Test | Requirements |
|------|-------------|
| Full flow test | All Sprint 3 |
| Variable validation | 5.2, 5.3 Variable Form |
| API key management | 7.1, 7.2, 7.3 API Keys UI |
| Streaming output | 6.1, 6.2 Streaming Display |
| Run history filters | 8.2 Run History Filters |
| Error handling | 10.3 Error Messages |
| Cost calculation | 9.2 Cost Estimation |
| Re-run from history | 8.3 Run Detail View |
| Multiple providers | 2.1-2.4 Provider Integration |
| Responsive design | 11.1 Responsive Layouts |
| Keyboard navigation | 11.2 Keyboard Accessibility |

## Configuration

### `playwright.config.ts`

Configuration includes:

- **Base URL**: `http://localhost:3000`
- **Timeout**: 30 seconds per test
- **Retries**: 2 on CI, 0 locally
- **Workers**: Parallel on local, serial on CI
- **Projects**: Chrome, Firefox, Safari, Mobile Chrome, Mobile Safari
- **Web Server**: Auto-starts `npm run dev` before tests
- **Screenshots**: On failure only
- **Traces**: On first retry

## Mocking

### API Mocking

For faster, more reliable tests, mock backend API calls:

```typescript
// Mock successful run
await page.route('**/api/v1/runs/prompts/*/run', route => {
  route.fulfill({
    status: 200,
    contentType: 'text/event-stream',
    body: 'event: start\ndata: {"run_id": "123"}\n\n'
  });
});
```

### Authentication Mocking

For tests that don't need real authentication:

```typescript
// Set auth token directly
await page.context().addCookies([
  {
    name: 'auth-token',
    value: 'test-token',
    domain: 'localhost',
    path: '/'
  }
]);
```

## Debugging Tests

### Visual Debugging

```bash
# Run with UI
npm run test:e2e:ui

# Debug specific test
npx playwright test --debug -g "Full flow"
```

### Trace Viewer

```bash
# Generate trace
npx playwright test --trace on

# View trace
npx playwright show-trace trace.zip
```

### Screenshots

Failed tests automatically save screenshots to `test-results/`.

To manually take screenshots:

```typescript
await page.screenshot({ path: 'screenshot.png' });
```

## CI/CD Integration

These tests run automatically on:
- Pull requests to `main` branch
- Commits to `main` branch

CI configuration: `.github/workflows/frontend-e2e.yml`

### CI Environment Setup

```yaml
- name: Install Playwright
  run: npx playwright install --with-deps

- name: Run E2E tests
  run: npm run test:e2e

- name: Upload test results
  if: always()
  uses: actions/upload-artifact@v3
  with:
    name: playwright-report
    path: playwright-report/
```

## Troubleshooting

### Tests Timing Out

Increase timeout in test:

```typescript
test('slow test', async ({ page }) => {
  test.setTimeout(60000); // 60 seconds
  // ...
});
```

### Element Not Found

Add explicit waits:

```typescript
await page.waitForSelector('button:has-text("Submit")', {
  state: 'visible',
  timeout: 5000
});
```

### Flaky Tests

1. Add `test.retry(2)` for specific tests
2. Use `waitForLoadState('networkidle')`
3. Increase timeouts
4. Mock network requests

### Browser Not Installed

```bash
npx playwright install chromium
npx playwright install firefox
npx playwright install webkit
```

### Port Already in Use

Kill process using port 3000:

```bash
lsof -ti:3000 | xargs kill -9
```

## Best Practices

### DO:
- ✅ Use data-testid attributes for reliable selectors
- ✅ Mock API calls for speed and reliability
- ✅ Test both success and error paths
- ✅ Use descriptive test names
- ✅ Clean up test data after each test
- ✅ Test keyboard navigation
- ✅ Test mobile viewports

### DON'T:
- ❌ Rely on timing-based waits (`page.waitForTimeout()`)
- ❌ Use overly specific selectors
- ❌ Test implementation details
- ❌ Skip accessibility testing
- ❌ Hardcode test data
- ❌ Leave console errors ignored

## Adding New Tests

When adding new Sprint 3 features:

1. Create test with descriptive name
2. Add docstring with requirements reference
3. Use helper functions from `test-utils.ts`
4. Test both desktop and mobile if applicable
5. Test keyboard navigation
6. Add error cases
7. Update this README

Example:

```typescript
test('Feature name: Test description', async ({ page }) => {
  /**
   * Requirements: X.Y Feature Name
   */
  await login(page);

  // Test implementation

  // Verify success
  await expect(page.locator('text=Success')).toBeVisible();
});
```

## Performance Testing

For performance-sensitive features:

```typescript
test('Streaming performance', async ({ page }) => {
  const startTime = Date.now();

  await runPrompt(page, { text: 'test' });
  await waitForStreamingComplete(page);

  const duration = Date.now() - startTime;
  expect(duration).toBeLessThan(5000); // 5 seconds
});
```

## Accessibility Testing

Test with screen reader simulation:

```typescript
test('Keyboard navigation', async ({ page }) => {
  await page.goto('/prompts');

  // Tab through elements
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');

  // Verify focus
  const focused = page.locator(':focus');
  await expect(focused).toBeVisible();
});
```

## Related Documentation

- [Sprint 3 Requirements](../../.claude/specs/sprint-3-variable-llm-integration/requirements.md)
- [Sprint 3 Design](../../.claude/specs/sprint-3-variable-llm-integration/design.md)
- [Sprint 3 Tasks](../../.claude/specs/sprint-3-variable-llm-integration/tasks.md)
- [Playwright Documentation](https://playwright.dev/)

## Test Coverage

Target coverage for Sprint 3 UI flows: **80%+**

To measure:

```bash
# Run all tests
npm run test:e2e

# Check test report
npx playwright show-report
```
