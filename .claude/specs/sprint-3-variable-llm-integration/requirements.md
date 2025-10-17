# Requirements Document
# Sprint 3: Variable System & LLM Integration

**Version:** 1.0
**Last Updated:** October 16, 2025
**Status:** Draft
**Sprint Theme:** Make prompts dynamic and executable

---

## Introduction

Sprint 3 focuses on transforming static prompts into dynamic, executable workflows by implementing a robust variable system and integrating multiple LLM providers. This sprint enables users to inject dynamic values into prompts and execute them against OpenAI, Anthropic, and Google Gemini models with real-time streaming responses.

### Goals
1. Enable dynamic prompt execution with variable substitution
2. Integrate multiple LLM providers (OpenAI, Anthropic, Google Gemini)
3. Implement secure API key management with encryption
4. Provide real-time streaming responses for prompt execution
5. Track execution history with detailed run metadata

### Success Criteria
- Users can define variables in prompts using `{{variable_name}}` syntax
- Variables are automatically extracted and presented in a form for user input
- Prompts can be executed against any supported LLM provider
- API keys are encrypted at rest and securely managed
- Execution responses stream in real-time
- All runs are saved with full context (inputs, outputs, metadata)
- Run history is browsable and searchable

---

## Requirements

### Requirement 1: Template Service for Variable Parsing and Injection

**User Story:** As a user, I want to use variables in my prompts so that I can create reusable templates that adapt to different contexts.

#### 1.1 Variable Detection
**WHEN** a prompt content string is provided
**THEN** the system **SHALL** parse and extract all variables using the pattern `{{variable_name}}`

**Acceptance Criteria:**
- Variables must match the regex pattern: `\{\{([a-zA-Z0-9_-]+)\}\}`
- Variable names can contain alphanumeric characters, underscores, and hyphens
- Duplicate variable names are removed (return unique set)
- Variables are returned in alphabetical order
- Invalid syntax patterns are ignored
- Nested braces like `{{{var}}}` are treated as a single variable `{var}`

#### 1.2 Variable Injection
**WHEN** a prompt template with variables is executed with variable values
**THEN** the system **SHALL** replace all `{{variable_name}}` occurrences with provided values

**Acceptance Criteria:**
- All variable placeholders are replaced with exact values provided
- Variables without provided values cause validation error
- Special characters in values are properly escaped
- Multiple occurrences of same variable are all replaced
- Original prompt template remains unchanged in database
- Whitespace inside `{{ var }}` is trimmed

#### 1.3 Variable Validation
**WHEN** a run execution is requested with variable values
**THEN** the system **SHALL** validate that all required variables have values

**Acceptance Criteria:**
- All variables detected in prompt must have corresponding values
- Empty string values are considered invalid
- Extra variables (not in prompt) are ignored without error
- Validation errors return HTTP 400 with detailed error message
- Error message lists all missing variables

---

### Requirement 2: LLM Provider Integration

**User Story:** As a user, I want to execute prompts against different LLM providers (OpenAI, Anthropic, Google Gemini) so that I can choose the best model for my use case.

#### 2.1 Provider Factory Pattern
**WHEN** a run execution is requested with a specific provider
**THEN** the system **SHALL** instantiate the correct provider client based on provider name

**Acceptance Criteria:**
- Supported providers: `openai`, `anthropic`, `google`
- Provider name is case-insensitive
- Invalid provider name returns HTTP 400 error
- Each provider client implements common interface
- Provider configuration (base URL, timeout) is centralized

#### 2.2 OpenAI Integration
**WHEN** executing a prompt with OpenAI provider
**THEN** the system **SHALL** use OpenAI SDK to call the API with proper authentication

**Acceptance Criteria:**
- Supports models: `gpt-4`, `gpt-4-turbo`, `gpt-3.5-turbo`
- API key is retrieved from encrypted storage
- Streaming responses are supported
- Token usage is tracked and returned
- Rate limit errors (429) are handled gracefully
- Network errors trigger retry logic (max 3 retries)

#### 2.3 Anthropic Integration
**WHEN** executing a prompt with Anthropic provider
**THEN** the system **SHALL** use Anthropic SDK to call the API with proper authentication

**Acceptance Criteria:**
- Supports models: `claude-3-opus`, `claude-3-sonnet`, `claude-3-haiku`, `claude-3-5-sonnet`
- API key is retrieved from encrypted storage
- Streaming responses are supported via Server-Sent Events (SSE)
- Token usage is tracked and returned
- Rate limit errors (429) are handled gracefully
- Network errors trigger retry logic (max 3 retries)

#### 2.4 Google Gemini Integration
**WHEN** executing a prompt with Google provider
**THEN** the system **SHALL** use Google Generative AI SDK to call the API with proper authentication

**Acceptance Criteria:**
- Supports models: `gemini-pro`, `gemini-pro-vision`
- API key is retrieved from encrypted storage
- Streaming responses are supported
- Token usage is tracked and returned
- Rate limit errors (429) are handled gracefully
- Network errors trigger retry logic (max 3 retries)

---

### Requirement 3: Run Execution Endpoint

**User Story:** As a user, I want to execute a prompt with variable values against an LLM so that I can get AI-generated responses.

#### 3.1 Run Execution API
**WHEN** a POST request is made to `/api/v1/prompts/{id}/run`
**THEN** the system **SHALL** execute the prompt with provided variables and return streaming response

**Acceptance Criteria:**
- Endpoint requires authentication (JWT token)
- Request body includes: `variables` (dict), `provider` (string), `model` (string)
- Variables are validated before execution
- Prompt must exist and be accessible to user's workspace
- Response streams using Server-Sent Events (SSE)
- Each SSE event contains: `event` type and `data` payload
- Final event includes token usage and cost estimate

#### 3.2 Streaming Response Format
**WHEN** a prompt is executing
**THEN** the system **SHALL** stream response chunks in real-time using SSE

**Acceptance Criteria:**
- SSE events follow format: `event: <type>\ndata: <json>\n\n`
- Event types: `start`, `chunk`, `end`, `error`
- `start` event includes run_id
- `chunk` events include text fragments
- `end` event includes full response, token usage, duration
- `error` event includes error message and stops stream
- Connection is kept alive until completion or error

#### 3.3 Run History Persistence
**WHEN** a prompt execution completes (success or failure)
**THEN** the system **SHALL** save the run record to database

**Acceptance Criteria:**
- Run record includes: prompt_id, user_id, workspace_id, variables, provider, model, status
- Status values: `running`, `completed`, `failed`
- For completed runs: response_text, token_usage, cost, duration_ms
- For failed runs: error_message, error_type
- Timestamps: created_at, completed_at
- Runs are associated with correct workspace for access control

---

### Requirement 4: API Key Management

**User Story:** As a user, I want to securely store and manage my LLM provider API keys so that I can use them for prompt execution without exposing them.

#### 4.1 API Key Storage
**WHEN** a user adds an API key for a provider
**THEN** the system **SHALL** encrypt and store the key securely

**Acceptance Criteria:**
- API keys are encrypted using AES-256 before storage
- Encryption key is stored in environment variable (not in database)
- Each API key record includes: user_id, workspace_id, provider, encrypted_key, created_at
- API keys are workspace-scoped (not user-scoped)
- Multiple keys can be stored per provider per workspace
- One key is marked as "default" per provider per workspace

#### 4.2 API Key CRUD Endpoints
**WHEN** managing API keys
**THEN** the system **SHALL** provide full CRUD operations

**Acceptance Criteria:**
- `POST /api/v1/api-keys` - Create new API key
- `GET /api/v1/api-keys` - List all keys for workspace (keys are masked)
- `GET /api/v1/api-keys/{id}` - Get single key (key is masked)
- `PATCH /api/v1/api-keys/{id}` - Update key name or set as default
- `DELETE /api/v1/api-keys/{id}` - Delete API key
- List endpoint returns keys masked: `sk-***************abc`
- Only users with workspace admin/owner role can manage keys
- Deleted keys are soft-deleted (not physically removed)

#### 4.3 API Key Testing
**WHEN** a user wants to verify an API key works
**THEN** the system **SHALL** provide a test endpoint

**Acceptance Criteria:**
- `POST /api/v1/api-keys/{id}/test` - Test API key connection
- Test makes minimal API call to provider (e.g., list models)
- Returns success/failure status
- On failure, returns error message from provider
- Test call does not count against run quota
- Test completes within 5 seconds or times out

---

### Requirement 5: Frontend Variable Form Auto-Generation

**User Story:** As a user, I want the UI to automatically generate input fields for variables in my prompt so that I can easily provide values before running.

#### 5.1 Variable Detection in UI
**WHEN** viewing a prompt in the frontend
**THEN** the UI **SHALL** detect all variables and display them

**Acceptance Criteria:**
- Variables are extracted using same regex as backend
- Each variable is displayed with its name
- Variables maintain alphabetical order
- Variable names are displayed in human-readable format (underscores → spaces, capitalize)

#### 5.2 Dynamic Form Generation
**WHEN** a user clicks "Run" on a prompt
**THEN** a modal **SHALL** appear with auto-generated form fields for each variable

**Acceptance Criteria:**
- Each variable gets a text input field
- Field labels match variable names (formatted)
- All fields are required by default
- Placeholder text shows variable name in lowercase
- Form validates that all fields have values before allowing submission
- Form supports keyboard shortcuts (Enter to submit)

#### 5.3 Variable Input Persistence
**IF** a user has run a prompt before with variable values
**THEN** the form **SHALL** pre-populate with previously used values

**Acceptance Criteria:**
- Last used values are retrieved from most recent run
- Values are populated in form fields
- User can modify pre-populated values
- Pre-population only applies to same prompt
- Pre-population respects workspace context

---

### Requirement 6: Run Interface with Streaming Output

**User Story:** As a user, I want to see LLM responses streaming in real-time as they generate so that I have immediate feedback.

#### 6.1 Run Execution UI
**WHEN** a user submits the variable form
**THEN** the UI **SHALL** initiate run execution and display streaming response

**Acceptance Criteria:**
- "Run" button shows loading state during execution
- Modal transitions to execution view
- Execution view shows: prompt template, injected variables, streaming output
- Output area displays text as it arrives (chunk by chunk)
- Scroll position auto-follows new content
- User can manually scroll without disrupting auto-scroll

#### 6.2 Streaming Display
**WHEN** SSE events are received from backend
**THEN** the UI **SHALL** render them in real-time

**Acceptance Criteria:**
- Text chunks are appended to output area immediately
- Markdown formatting is applied (if supported)
- Code blocks are syntax-highlighted
- Loading indicator shows during `start` phase
- Completion indicator shows on `end` event
- Error messages are displayed prominently on `error` event

#### 6.3 Execution Metadata Display
**WHEN** a run completes
**THEN** the UI **SHALL** display execution metadata

**Acceptance Criteria:**
- Metadata shown: provider, model, token count, cost estimate, duration
- Token count broken down: prompt tokens, completion tokens, total tokens
- Cost calculated based on provider pricing
- Duration displayed in human-readable format (e.g., "2.3s")
- User can copy response to clipboard
- User can re-run with same variables

---

### Requirement 7: API Key Settings Page

**User Story:** As a workspace admin, I want to manage API keys for different LLM providers so that my team can execute prompts.

#### 7.1 API Key List View
**WHEN** navigating to API key settings
**THEN** the UI **SHALL** display all configured API keys

**Acceptance Criteria:**
- Keys are grouped by provider (OpenAI, Anthropic, Google)
- Each key shows: provider logo, key name, masked key value, connection status
- Connection status: `active` (green), `untested` (gray), `error` (red)
- Default key is indicated with badge
- Keys are sorted by provider, then by created date
- Empty state shows helpful message with "Add Key" CTA

#### 7.2 Add API Key Form
**WHEN** a user clicks "Add API Key"
**THEN** a modal **SHALL** appear with form to input key details

**Acceptance Criteria:**
- Form fields: Provider (dropdown), Key Name (text), API Key (password input)
- Provider dropdown shows: OpenAI, Anthropic, Google
- Key name is optional (defaults to "Default Key")
- API key field masks input characters
- "Show/Hide" toggle for API key field
- "Test Connection" button validates key before saving
- Form validates required fields
- Success message on save

#### 7.3 API Key Actions
**WHEN** managing existing API keys
**THEN** users **SHALL** have options to edit, test, or delete keys

**Acceptance Criteria:**
- Each key has action menu: Edit, Test Connection, Set as Default, Delete
- Edit opens modal to change key name only (not key value)
- Test Connection shows loading state and result
- Set as Default updates default flag (only one per provider)
- Delete shows confirmation modal
- Deleted keys show as "deleted" but remain in database
- Actions are disabled for users without admin permissions

---

### Requirement 8: Run History Page

**User Story:** As a user, I want to view all my past prompt executions so that I can reference previous results and re-run prompts.

#### 8.1 Run History List
**WHEN** navigating to run history
**THEN** the UI **SHALL** display all past runs in reverse chronological order

**Acceptance Criteria:**
- Each run card shows: prompt name, variables used, provider/model, status, timestamp
- Status indicators: success (green check), failed (red X), running (spinner)
- Runs are paginated (20 per page)
- Infinite scroll loads more runs
- Loading states for initial load and pagination

#### 8.2 Run History Filters
**WHEN** filtering run history
**THEN** users **SHALL** be able to filter by date range, prompt, status

**Acceptance Criteria:**
- Date range picker: Last 7 days, Last 30 days, Custom range
- Prompt dropdown: All prompts, specific prompt
- Status dropdown: All, Success, Failed
- Filters apply immediately (debounced)
- Filter state persists in URL query params
- Clear filters button resets all

#### 8.3 Run Detail View
**WHEN** clicking on a run in history
**THEN** a detail modal **SHALL** show full run information

**Acceptance Criteria:**
- Detail view shows: prompt template, variable values, full response, metadata
- Metadata: provider, model, tokens, cost, duration, timestamp
- Response is formatted (markdown, code highlighting)
- User can copy response to clipboard
- "Re-run" button pre-fills variable form with same values
- "View Prompt" button navigates to prompt detail page

---

### Requirement 9: Token and Cost Tracking

**User Story:** As a user, I want to see how many tokens each run consumed and estimated cost so that I can manage my LLM usage.

#### 9.1 Token Usage Calculation
**WHEN** a run completes
**THEN** the system **SHALL** calculate and store token usage

**Acceptance Criteria:**
- Token usage includes: prompt_tokens, completion_tokens, total_tokens
- Token counts retrieved from provider API response
- If provider doesn't return tokens, estimate using tiktoken (OpenAI) or similar
- Token usage is stored in run record

#### 9.2 Cost Estimation
**WHEN** token usage is known
**THEN** the system **SHALL** estimate cost based on provider pricing

**Acceptance Criteria:**
- Cost calculation uses latest provider pricing per 1K tokens
- Pricing table stored in config: provider → model → input_price → output_price
- Cost = (prompt_tokens / 1000 * input_price) + (completion_tokens / 1000 * output_price)
- Cost is stored in USD with 4 decimal precision
- Cost is displayed in UI with currency symbol

#### 9.3 Usage Dashboard (Future)
**IF** cost tracking is implemented
**THEN** a usage dashboard **MAY** show aggregate statistics

**Acceptance Criteria:**
- Dashboard shows: total runs, total tokens, total cost (by period)
- Period filters: Today, This Week, This Month, All Time
- Breakdown by provider and model
- Chart showing usage over time
- Export usage data as CSV

---

### Requirement 10: Error Handling and Retry Logic

**User Story:** As a user, I want the system to gracefully handle errors and retry transient failures so that my runs succeed even if there are temporary issues.

#### 10.1 Error Classification
**WHEN** an error occurs during run execution
**THEN** the system **SHALL** classify error type

**Acceptance Criteria:**
- Error types: `rate_limit`, `invalid_api_key`, `network_error`, `timeout`, `invalid_request`, `unknown`
- Rate limit errors (HTTP 429) are retried automatically
- Invalid API key errors fail immediately without retry
- Network errors retry up to 3 times
- Timeout errors (>30s) fail without retry
- Invalid request errors (HTTP 400) fail without retry

#### 10.2 Retry Strategy
**IF** an error is retryable
**THEN** the system **SHALL** retry with exponential backoff

**Acceptance Criteria:**
- Retry delays: 1s, 2s, 4s (exponential backoff)
- Maximum 3 retry attempts
- Retry logic is transparent to user (user sees single request)
- Final failure returns error message to user
- Retry count is logged for debugging

#### 10.3 User-Facing Error Messages
**WHEN** a run fails
**THEN** the UI **SHALL** display helpful error message

**Acceptance Criteria:**
- Error messages are human-readable (not raw API errors)
- Suggested actions provided where applicable
- Error types:
  - "API key is invalid. Please check your settings."
  - "Rate limit exceeded. Please try again in a few minutes."
  - "Network error. Please check your connection."
  - "Request timed out. Try a shorter prompt or different model."
- Error details available in run history for debugging

---

### Requirement 11: Responsive Design and Accessibility

**User Story:** As a user, I want the run interface and settings pages to work well on all devices and be accessible.

#### 11.1 Responsive Layouts
**WHEN** viewing on different screen sizes
**THEN** the UI **SHALL** adapt appropriately

**Acceptance Criteria:**
- Desktop (≥1024px): Full-width modals, side-by-side layouts
- Tablet (768-1023px): Reduced padding, stacked layouts where needed
- Mobile (≤767px): Full-screen modals, vertical stacking, larger touch targets
- Run output scrolls independently of page
- All buttons have minimum 44x44px touch target

#### 11.2 Keyboard Navigation
**WHEN** using keyboard only
**THEN** all features **SHALL** be accessible

**Acceptance Criteria:**
- Tab order follows logical flow
- Enter key submits forms
- Escape key closes modals
- Focus indicators are visible
- Skip links for screen readers
- Keyboard shortcuts documented

#### 11.3 ARIA Labels
**WHEN** using screen readers
**THEN** all interactive elements **SHALL** have proper ARIA labels

**Acceptance Criteria:**
- Form inputs have associated labels
- Buttons have descriptive aria-label
- Loading states announced to screen readers
- Error messages associated with form fields via aria-describedby
- Modal dialogs have aria-modal and aria-labelledby

---

## Non-Functional Requirements

### Performance
- API response time (excluding LLM processing): <200ms (p95)
- Variable extraction: <10ms for prompts up to 10,000 characters
- SSE event delivery: <50ms latency from provider response
- Run history page load: <500ms for 100 runs

### Security
- All API keys encrypted at rest using AES-256
- Encryption keys stored in environment variables (not in code)
- API keys never logged or exposed in error messages
- API keys masked in all API responses
- All endpoints require authentication
- Workspace-level access control enforced

### Scalability
- System supports 100 concurrent run executions
- Database queries optimized with proper indexes
- Connection pooling for database and Redis
- Rate limiting per user/workspace to prevent abuse

### Reliability
- Run execution success rate >99%
- Graceful degradation if one provider is down
- Automatic retry for transient failures
- Error logging for debugging
- Health check endpoint for monitoring

---

## Edge Cases and Constraints

### Edge Cases
1. **Empty Variable Values:** Validation error, user must provide values
2. **Very Long Prompts:** Truncate at provider token limit with warning
3. **Invalid Provider/Model:** Return HTTP 400 with list of valid options
4. **Concurrent Runs:** Queue runs if system is at capacity
5. **API Key Rotation:** Users can add new key and delete old without downtime
6. **Streaming Interruption:** If connection drops, run continues but user sees error
7. **Malformed Variable Syntax:** `{{var}}` valid, `{var}` or `{{var}` ignored

### Constraints
- Maximum prompt length: 100,000 characters
- Maximum variable value length: 10,000 characters
- Maximum concurrent runs per user: 5
- Run timeout: 30 seconds (fails if LLM takes longer)
- API key storage: 1,000 keys per workspace
- Run history retention: 90 days (configurable)

---

## Dependencies

### Internal Dependencies
- Sprint 1: Authentication system (JWT, Supabase Auth)
- Sprint 2: Prompt CRUD and variable detection service

### External Dependencies
- OpenAI Python SDK (v1.0+)
- Anthropic Python SDK (v0.18+)
- Google Generative AI Python SDK (v0.3+)
- Cryptography library for AES-256 encryption
- Server-Sent Events (SSE) support in FastAPI
- React Query for frontend data fetching

### Infrastructure Dependencies
- Supabase PostgreSQL for data storage
- Redis for caching and rate limiting
- Environment variables for encryption keys
- Secure storage for API keys (encrypted)

---

## Out of Scope (Future Sprints)

The following features are explicitly out of scope for Sprint 3:

- Flow/workflow execution (Sprint 5+)
- Model selection UI (moved to workflow node level)
- Prompt scheduling or automation
- Batch processing of multiple runs
- Advanced cost analytics and budgeting
- Custom model fine-tuning
- Local model execution
- Image generation models
- Multi-modal inputs (images, audio)
- Collaborative run sharing
- Run comparisons and A/B testing

---

## Acceptance Testing Plan

### Test Scenarios

#### Scenario 1: Variable Detection and Injection
1. Create prompt with variables: `"Hello {{name}}, you are {{age}} years old"`
2. Verify variables extracted: `["age", "name"]` (alphabetical)
3. Submit run with values: `{"name": "Alice", "age": "25"}`
4. Verify injected prompt: `"Hello Alice, you are 25 years old"`

#### Scenario 2: OpenAI Execution
1. Add OpenAI API key
2. Create prompt: `"Summarize: {{text}}"`
3. Run with variable: `{"text": "Long article here..."}`
4. Verify streaming response
5. Verify run saved with token usage

#### Scenario 3: API Key Management
1. Add API key for OpenAI
2. Test connection (should succeed)
3. Add invalid API key
4. Test connection (should fail with error)
5. Set first key as default
6. Delete second key

#### Scenario 4: Run History
1. Execute 5 prompts
2. Navigate to run history
3. Verify all 5 runs appear
4. Filter by specific prompt
5. Click run to view details
6. Re-run with same variables

#### Scenario 5: Error Handling
1. Execute run without API key (should fail with clear error)
2. Execute run with invalid provider (should fail with HTTP 400)
3. Simulate rate limit (should retry and eventually fail)
4. Check run history shows failed status with error message

---

## Glossary

- **Variable:** Dynamic placeholder in prompt using `{{name}}` syntax
- **Template Service:** Backend service that parses variables and injects values
- **Provider:** LLM service provider (OpenAI, Anthropic, Google)
- **Model:** Specific AI model within a provider (e.g., gpt-4, claude-3-opus)
- **Run:** Single execution of a prompt with specific variable values
- **Streaming Response:** Real-time text generation using Server-Sent Events
- **Token:** Unit of text processed by LLM (roughly 4 characters or 0.75 words)
- **Cost Estimation:** Calculated cost based on token usage and provider pricing
- **Encryption at Rest:** Data encrypted before storage in database

---

**Document Status:** Ready for Review
**Next Steps:** Design document creation
**Reviewers:** Product Team, Engineering Team
**Last Updated:** October 16, 2025
