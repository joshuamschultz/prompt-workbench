/**
 * Test Utilities for Playwright E2E Tests
 *
 * Provides helper functions for common test scenarios.
 */

import { Page, expect } from '@playwright/test';

/**
 * Login helper function
 */
export async function login(page: Page, email: string = 'test@example.com', password: string = 'test-password-123') {
  await page.goto('/login');
  await page.fill('input[name="email"]', email);
  await page.fill('input[name="password"]', password);
  await page.click('button[type="submit"]');

  // Wait for redirect to dashboard
  await page.waitForURL('/dashboard', { timeout: 5000 });
}

/**
 * Add API key helper
 */
export async function addAPIKey(
  page: Page,
  provider: 'openai' | 'anthropic' | 'google',
  name: string,
  apiKey: string,
  testConnection: boolean = false
) {
  await page.goto('/settings/api-keys');

  await page.click('button:has-text("Add API Key")');
  await page.selectOption('select[name="provider"]', provider);
  await page.fill('input[name="name"]', name);
  await page.fill('input[name="api_key"]', apiKey);

  if (testConnection) {
    await page.click('button:has-text("Test Connection")');
    // Wait for test result
    await page.waitForSelector('text=Connection successful', { timeout: 5000 });
  }

  await page.click('button:has-text("Save")');

  // Wait for modal to close
  await page.waitForSelector('text=' + name, { timeout: 5000 });
}

/**
 * Create prompt helper
 */
export async function createPrompt(
  page: Page,
  name: string,
  content: string,
  description?: string,
  tags?: string[]
) {
  await page.goto('/prompts');

  await page.click('button:has-text("New Prompt")');
  await page.fill('input[name="name"]', name);

  if (description) {
    await page.fill('textarea[name="description"]', description);
  }

  await page.fill('textarea[name="content"]', content);

  if (tags && tags.length > 0) {
    await page.fill('input[name="tags"]', tags.join(','));
  }

  await page.click('button:has-text("Create")');

  // Wait for prompt to appear
  await page.waitForSelector('text=' + name, { timeout: 5000 });
}

/**
 * Run prompt helper
 */
export async function runPrompt(
  page: Page,
  variables: Record<string, string>,
  waitForCompletion: boolean = true
) {
  // Assume already on prompt page
  await page.click('button:has-text("Run Prompt")');

  // Fill variables
  for (const [key, value] of Object.entries(variables)) {
    await page.fill(`input[name="${key}"]`, value);
  }

  await page.click('button:has-text("Run")');

  if (waitForCompletion) {
    // Wait for completion
    await page.waitForSelector('text=Completed', { timeout: 15000 });
  }
}

/**
 * Wait for SSE streaming to complete
 */
export async function waitForStreamingComplete(page: Page, timeout: number = 15000) {
  await page.waitForSelector('text=Completed', { timeout });
}

/**
 * Extract variables from prompt content
 */
export function extractVariables(content: string): string[] {
  const regex = /\{\{([a-zA-Z0-9_-]+)\}\}/g;
  const matches = [...content.matchAll(regex)];
  const variables = matches.map(match => match[1]);
  return [...new Set(variables)].sort();
}

/**
 * Mock API response
 * Note: This requires setting up MSW or similar mocking library
 */
export async function mockAPIResponse(page: Page, url: string, response: any) {
  await page.route(url, route => {
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(response)
    });
  });
}

/**
 * Mock SSE streaming response
 */
export async function mockSSEStream(page: Page, url: string, chunks: string[]) {
  await page.route(url, route => {
    const events = [
      `event: start\ndata: {"run_id": "test-run-id", "status": "running"}\n\n`,
      ...chunks.map(chunk => `event: chunk\ndata: {"text": "${chunk}"}\n\n`),
      `event: end\ndata: {"response_text": "${chunks.join('')}", "total_tokens": 100, "cost": 0.001, "duration_ms": 1500}\n\n`
    ];

    route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: events.join('')
    });
  });
}

/**
 * Verify element has focus
 */
export async function verifyFocused(page: Page, selector: string) {
  const element = page.locator(selector);
  const focused = page.locator(':focus');
  await expect(element).toHaveAttribute('data-focused', 'true');
}

/**
 * Get all visible elements matching selector
 */
export async function getAllVisible(page: Page, selector: string) {
  const elements = page.locator(selector);
  const count = await elements.count();
  const visible = [];

  for (let i = 0; i < count; i++) {
    const element = elements.nth(i);
    if (await element.isVisible()) {
      visible.push(element);
    }
  }

  return visible;
}

/**
 * Wait for toast notification
 */
export async function waitForToast(page: Page, message: string, timeout: number = 5000) {
  await page.waitForSelector(`text=${message}`, { timeout });
}

/**
 * Clear all data (for test cleanup)
 */
export async function clearTestData(page: Page) {
  // Delete all prompts
  await page.goto('/prompts');
  const deleteButtons = page.locator('button[aria-label="Delete"]');
  const count = await deleteButtons.count();

  for (let i = 0; i < count; i++) {
    await deleteButtons.first().click();
    await page.click('button:has-text("Confirm")');
  }

  // Delete all API keys
  await page.goto('/settings/api-keys');
  const apiKeyDeleteButtons = page.locator('button[aria-label*="Delete"]');
  const apiKeyCount = await apiKeyDeleteButtons.count();

  for (let i = 0; i < apiKeyCount; i++) {
    await apiKeyDeleteButtons.first().click();
    await page.click('button:has-text("Confirm")');
  }
}

/**
 * Take screenshot with timestamp
 */
export async function takeTimestampedScreenshot(page: Page, name: string) {
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
  await page.screenshot({ path: `screenshots/${name}-${timestamp}.png`, fullPage: true });
}

/**
 * Verify network request was made
 */
export async function verifyNetworkRequest(page: Page, urlPattern: string, method: string = 'GET') {
  const requests: any[] = [];

  page.on('request', request => {
    if (request.url().includes(urlPattern) && request.method() === method) {
      requests.push(request);
    }
  });

  return requests;
}

/**
 * Wait for element to be removed from DOM
 */
export async function waitForRemoval(page: Page, selector: string, timeout: number = 5000) {
  await page.waitForSelector(selector, { state: 'detached', timeout });
}
