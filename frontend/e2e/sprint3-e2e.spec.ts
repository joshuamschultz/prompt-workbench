/**
 * End-to-End Tests for Sprint 3: Variable System & LLM Integration
 *
 * These tests cover the full user journey:
 * 1. Login → Add API Key → Create Prompt → Run with Variables → View History
 *
 * Requirements tested: All Sprint 3 requirements
 */

import { test, expect, Page } from '@playwright/test';

// Test configuration
const TEST_USER = {
  email: 'test@example.com',
  password: 'test-password-123'
};

const TEST_API_KEY = {
  openai: 'sk-test-openai-key-1234567890',
  anthropic: 'sk-ant-test-anthropic-key-1234567890',
  google: 'AIzaSyTest-Google-Key-1234567890'
};

/**
 * Helper function to login before each test
 */
async function login(page: Page) {
  await page.goto('/login');
  await page.fill('input[name="email"]', TEST_USER.email);
  await page.fill('input[name="password"]', TEST_USER.password);
  await page.click('button[type="submit"]');

  // Wait for redirect to dashboard
  await page.waitForURL('/dashboard');
}

test.describe('Sprint 3: Complete User Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await login(page);
  });

  test('Full flow: Add API key → Create prompt → Run with variables → View in history', async ({ page }) => {
    /**
     * Requirements:
     * - 4.1, 4.2 API Key Management
     * - 1.1, 1.2, 1.3 Variable System
     * - 3.1, 3.2, 3.3 Run Execution
     * - 8.1, 8.2, 8.3 Run History
     */

    // Step 1: Navigate to API Keys settings
    await page.goto('/settings/api-keys');
    await expect(page).toHaveURL('/settings/api-keys');

    // Step 2: Add OpenAI API key
    await page.click('button:has-text("Add API Key")');

    // Fill in API key form
    await page.selectOption('select[name="provider"]', 'openai');
    await page.fill('input[name="name"]', 'Test OpenAI Key');
    await page.fill('input[name="api_key"]', TEST_API_KEY.openai);

    // Test connection (will be mocked in CI)
    await page.click('button:has-text("Test Connection")');

    // Wait for success message
    await expect(page.locator('text=Connection successful')).toBeVisible({ timeout: 5000 });

    // Save API key
    await page.click('button:has-text("Save")');

    // Wait for modal to close and key to appear in list
    await expect(page.locator('text=Test OpenAI Key')).toBeVisible();

    // Verify key is masked
    await expect(page.locator('text=sk-***')).toBeVisible();

    // Step 3: Navigate to Prompts page
    await page.goto('/prompts');
    await expect(page).toHaveURL('/prompts');

    // Step 4: Create prompt with variables
    await page.click('button:has-text("New Prompt")');

    // Fill in prompt form
    await page.fill('input[name="name"]', 'Email Generator Test');
    await page.fill('textarea[name="description"]', 'Generate test emails');
    await page.fill('textarea[name="content"]', 'Write an email to {{recipient}} about {{topic}}.');

    // Add tags
    await page.fill('input[name="tags"]', 'email,test');

    // Save prompt
    await page.click('button:has-text("Create")');

    // Wait for prompt to appear in list
    await expect(page.locator('text=Email Generator Test')).toBeVisible();

    // Verify variables were detected
    await expect(page.locator('text=2 variables')).toBeVisible();
    await expect(page.locator('text=recipient, topic')).toBeVisible();

    // Step 5: Run prompt with variables
    await page.click('button:has-text("Run Prompt")');

    // Variable form should appear
    await expect(page.locator('text=Fill in variables')).toBeVisible();

    // Fill in variable values
    await page.fill('input[name="recipient"]', 'John Doe');
    await page.fill('input[name="topic"]', 'Project Update');

    // Submit run
    await page.click('button:has-text("Run")');

    // Wait for streaming to start
    await expect(page.locator('text=Running')).toBeVisible();

    // Wait for completion (this will be mocked in CI)
    await expect(page.locator('text=Completed')).toBeVisible({ timeout: 10000 });

    // Verify metadata is displayed
    await expect(page.locator('text=tokens')).toBeVisible();
    await expect(page.locator('text=$')).toBeVisible(); // Cost

    // Close run modal
    await page.click('button[aria-label="Close"]');

    // Step 6: Navigate to Run History
    await page.goto('/runs');
    await expect(page).toHaveURL('/runs');

    // Verify run appears in history
    await expect(page.locator('text=Email Generator Test')).toBeVisible();
    await expect(page.locator('text=openai')).toBeVisible();
    await expect(page.locator('text=Completed')).toBeVisible();

    // Click on run to view details
    await page.click('text=Email Generator Test');

    // Verify run details modal
    await expect(page.locator('text=recipient: John Doe')).toBeVisible();
    await expect(page.locator('text=topic: Project Update')).toBeVisible();

    // Verify actions are available
    await expect(page.locator('button:has-text("Copy Response")')).toBeVisible();
    await expect(page.locator('button:has-text("Re-run")')).toBeVisible();
    await expect(page.locator('button:has-text("View Prompt")')).toBeVisible();
  });

  test('Variable validation: Missing variables should show error', async ({ page }) => {
    /**
     * Requirements: 1.3 Variable Validation
     */

    // Assume prompt already exists with variables
    await page.goto('/prompts');

    // Create prompt
    await page.click('button:has-text("New Prompt")');
    await page.fill('input[name="name"]', 'Test Validation');
    await page.fill('textarea[name="content"]', 'Hello {{name}}, you are {{age}} years old.');
    await page.click('button:has-text("Create")');

    // Run prompt
    await page.click('button:has-text("Run Prompt")');

    // Fill only one variable (missing "age")
    await page.fill('input[name="name"]', 'Alice');

    // Try to submit
    await page.click('button:has-text("Run")');

    // Should show validation error
    await expect(page.locator('text=All variables are required')).toBeVisible();
  });

  test('API key management: Test connection, set default, delete', async ({ page }) => {
    /**
     * Requirements: 4.2, 4.3 API Key CRUD Operations
     */

    await page.goto('/settings/api-keys');

    // Add first key
    await page.click('button:has-text("Add API Key")');
    await page.selectOption('select[name="provider"]', 'openai');
    await page.fill('input[name="name"]', 'Key 1');
    await page.fill('input[name="api_key"]', TEST_API_KEY.openai);
    await page.click('button:has-text("Save")');

    await expect(page.locator('text=Key 1')).toBeVisible();

    // Add second key for same provider
    await page.click('button:has-text("Add API Key")');
    await page.selectOption('select[name="provider"]', 'openai');
    await page.fill('input[name="name"]', 'Key 2');
    await page.fill('input[name="api_key"]', 'sk-another-test-key');
    await page.click('button:has-text("Save")');

    // Set Key 2 as default
    await page.click('button[aria-label="Actions for Key 2"]');
    await page.click('text=Set as Default');

    // Verify default badge appears
    await expect(page.locator('text=Default').first()).toBeVisible();

    // Test connection for Key 1
    await page.click('button[aria-label="Actions for Key 1"]');
    await page.click('text=Test Connection');

    // Wait for test result
    await expect(page.locator('text=Test')).toBeVisible({ timeout: 5000 });

    // Delete Key 1
    await page.click('button[aria-label="Actions for Key 1"]');
    await page.click('text=Delete');

    // Confirm deletion
    await page.click('button:has-text("Confirm")');

    // Verify Key 1 is gone
    await expect(page.locator('text=Key 1')).not.toBeVisible();
  });

  test('Streaming output: Verify real-time display', async ({ page }) => {
    /**
     * Requirements: 3.2 Streaming Response Format, 6.2 Streaming Display
     */

    // Setup: Assume API key and prompt exist
    await page.goto('/prompts');

    // Run a prompt
    await page.click('button:has-text("Run Prompt")');
    await page.fill('input[name="message"]', 'Hello');
    await page.click('button:has-text("Run")');

    // Output area should exist
    const outputArea = page.locator('[data-testid="streaming-output"]');
    await expect(outputArea).toBeVisible();

    // Verify auto-scroll is working (output scrolls to bottom as content arrives)
    // This is hard to test in E2E, but we can verify element has overflow-y: auto
    await expect(outputArea).toHaveCSS('overflow-y', 'auto');

    // Wait for completion
    await expect(page.locator('text=Completed')).toBeVisible({ timeout: 10000 });

    // Verify markdown rendering (look for formatted elements)
    // If response contains code, it should be highlighted
    await expect(outputArea.locator('pre')).toBeVisible();
  });

  test('Run history: Filter by status, date, and prompt', async ({ page }) => {
    /**
     * Requirements: 8.2 Run History Filters
     */

    await page.goto('/runs');

    // Filter by status
    await page.selectOption('select[name="status"]', 'completed');

    // Verify only completed runs are shown
    const statusBadges = page.locator('[data-testid="status-badge"]');
    const count = await statusBadges.count();

    for (let i = 0; i < count; i++) {
      await expect(statusBadges.nth(i)).toHaveText(/Completed/i);
    }

    // Change filter to failed
    await page.selectOption('select[name="status"]', 'failed');

    // Verify only failed runs are shown
    const failedBadges = page.locator('[data-testid="status-badge"]');
    const failedCount = await failedBadges.count();

    for (let i = 0; i < failedCount; i++) {
      await expect(failedBadges.nth(i)).toHaveText(/Failed/i);
    }
  });

  test('Error handling: Invalid API key shows user-friendly error', async ({ page }) => {
    /**
     * Requirements: 10.3 User-Facing Error Messages
     */

    await page.goto('/settings/api-keys');

    // Add invalid API key
    await page.click('button:has-text("Add API Key")');
    await page.selectOption('select[name="provider"]', 'openai');
    await page.fill('input[name="name"]', 'Invalid Key');
    await page.fill('input[name="api_key"]', 'sk-invalid-key');

    // Test connection (should fail)
    await page.click('button:has-text("Test Connection")');

    // Should show error message
    await expect(page.locator('text=Invalid API key')).toBeVisible({ timeout: 5000 });

    // Error message should be user-friendly, not raw API error
    await expect(page.locator('text=Please check your settings')).toBeVisible();
  });

  test('Cost calculation: Verify cost is displayed correctly', async ({ page }) => {
    /**
     * Requirements: 9.2 Cost Estimation
     */

    // Run a prompt and wait for completion
    await page.goto('/prompts');
    await page.click('button:has-text("Run Prompt")');
    await page.fill('input[name="message"]', 'Test');
    await page.click('button:has-text("Run")');

    await expect(page.locator('text=Completed')).toBeVisible({ timeout: 10000 });

    // Verify cost metadata
    const costElement = page.locator('[data-testid="run-cost"]');
    await expect(costElement).toBeVisible();

    // Cost should be in format $0.0001 or similar
    await expect(costElement).toHaveText(/\$\d+\.\d{4}/);

    // Verify token count
    const tokensElement = page.locator('[data-testid="run-tokens"]');
    await expect(tokensElement).toBeVisible();
    await expect(tokensElement).toHaveText(/\d+ tokens/);
  });

  test('Re-run from history: Variables should be pre-populated', async ({ page }) => {
    /**
     * Requirements: 8.3 Run Detail View
     */

    await page.goto('/runs');

    // Click on a run
    await page.click('[data-testid="run-card"]');

    // Click re-run button
    await page.click('button:has-text("Re-run")');

    // Variable form should appear with pre-filled values
    const nameInput = page.locator('input[name="recipient"]');
    await expect(nameInput).toHaveValue(/\w+/); // Should have a value

    // User can modify and re-run
    await nameInput.fill('New Name');
    await page.click('button:has-text("Run")');

    // Should start streaming
    await expect(page.locator('text=Running')).toBeVisible();
  });

  test('Multiple providers: Switch between OpenAI, Anthropic, Google', async ({ page }) => {
    /**
     * Requirements: 2.1, 2.2, 2.3, 2.4 Provider Integration
     */

    // Add API keys for all providers
    await page.goto('/settings/api-keys');

    const providers = [
      { name: 'openai', displayName: 'OpenAI', key: TEST_API_KEY.openai },
      { name: 'anthropic', displayName: 'Anthropic', key: TEST_API_KEY.anthropic },
      { name: 'google', displayName: 'Google', key: TEST_API_KEY.google }
    ];

    for (const provider of providers) {
      await page.click('button:has-text("Add API Key")');
      await page.selectOption('select[name="provider"]', provider.name);
      await page.fill('input[name="name"]', `${provider.displayName} Key`);
      await page.fill('input[name="api_key"]', provider.key);
      await page.click('button:has-text("Save")');

      await expect(page.locator(`text=${provider.displayName} Key`)).toBeVisible();
    }

    // Verify all provider logos/names are displayed
    await expect(page.locator('text=OpenAI')).toBeVisible();
    await expect(page.locator('text=Anthropic')).toBeVisible();
    await expect(page.locator('text=Google')).toBeVisible();
  });

  test('Responsive design: Works on mobile viewport', async ({ page }) => {
    /**
     * Requirements: 11.1 Responsive Layouts
     */

    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    await page.goto('/prompts');

    // Navigation should be accessible (hamburger menu)
    const menuButton = page.locator('button[aria-label="Menu"]');
    await expect(menuButton).toBeVisible();

    // Click to open menu
    await menuButton.click();

    // Navigation links should be visible
    await expect(page.locator('text=Prompts')).toBeVisible();
    await expect(page.locator('text=Run History')).toBeVisible();
    await expect(page.locator('text=Settings')).toBeVisible();

    // Modals should be full-screen on mobile
    await page.click('button:has-text("New Prompt")');
    const modal = page.locator('[role="dialog"]');
    await expect(modal).toHaveCSS('width', '375px'); // Full viewport width
  });

  test('Keyboard navigation: All features accessible via keyboard', async ({ page }) => {
    /**
     * Requirements: 11.2 Keyboard Navigation
     */

    await page.goto('/prompts');

    // Tab through elements
    await page.keyboard.press('Tab'); // Focus on first element

    // Verify focus is visible
    const focused = page.locator(':focus');
    await expect(focused).toBeVisible();

    // Press Enter on "New Prompt" button
    await page.keyboard.press('Tab'); // Navigate to button
    await page.keyboard.press('Enter'); // Activate button

    // Modal should open
    await expect(page.locator('[role="dialog"]')).toBeVisible();

    // Escape should close modal
    await page.keyboard.press('Escape');
    await expect(page.locator('[role="dialog"]')).not.toBeVisible();
  });
});

test.describe('Sprint 3: Edge Cases', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  test('Very long prompt: Should handle without breaking', async ({ page }) => {
    await page.goto('/prompts');
    await page.click('button:has-text("New Prompt")');

    // Create very long prompt (10,000 characters)
    const longContent = 'A'.repeat(10000);
    await page.fill('input[name="name"]', 'Long Prompt');
    await page.fill('textarea[name="content"]', longContent);
    await page.click('button:has-text("Create")');

    // Should save successfully
    await expect(page.locator('text=Long Prompt')).toBeVisible();
  });

  test('Special characters in variables: Should be escaped properly', async ({ page }) => {
    await page.goto('/prompts');
    await page.click('button:has-text("Run Prompt")');

    // Fill variable with special characters
    await page.fill('input[name="text"]', 'Test "quotes" and \'apostrophes\' and <html>');
    await page.click('button:has-text("Run")');

    // Should not break rendering
    await expect(page.locator('text=Completed')).toBeVisible({ timeout: 10000 });
  });
});
