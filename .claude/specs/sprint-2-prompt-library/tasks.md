# Implementation Plan
# Sprint 2: Prompt Library

**Version:** 1.0
**Sprint Duration:** Week 2 (Phase 0 - Foundation & Local MVP)
**Status:** Ready for Execution

---

## Overview

This implementation plan breaks down Sprint 2 into actionable coding tasks following test-driven development principles. Each task is designed to be completed incrementally, with verification at every step.

**Total Estimated Effort:** 50-60 hours

---

## Task List

- [ ] 1. Set up database schema and migrations
  - Create Alembic migration for `prompts` table with all fields (id, workspace_id, user_id, name, description, content, tags, model_provider, model_name, variables, version, timestamps)
  - Create Alembic migration for `prompt_versions` table
  - Add indexes: workspace_id, user_id, tags (GIN), updated_at, full-text search
  - Add check constraint for model_provider enum
  - Run migrations locally and verify schema
  - _Requirements: 1, 2_

- [ ] 2. Create Pydantic models for prompts
  - [ ] 2.1 Create `app/models/prompt.py` with request/response models
    - Define `ModelProvider` enum (openai, anthropic, google)
    - Implement `PromptBase` with all core fields
    - Implement `PromptCreate` with tag validation (max 20 tags, max 30 chars each)
    - Implement `PromptUpdate` for partial updates
    - Implement `PromptResponse` with all fields including auto-detected variables
    - Implement `PromptListResponse` with pagination metadata
    - Implement `PromptVersionResponse` for version history
    - Add JSON schema examples for API documentation
    - _Requirements: 1, 2_

- [ ] 3. Create SQLAlchemy ORM models
  - [ ] 3.1 Create `app/schemas/prompt.py` with ORM models
    - Implement `Prompt` model with all columns matching database schema
    - Implement `PromptVersion` model
    - Add table-level indexes using `__table_args__`
    - Add check constraint for model_provider
    - Configure JSONB column for variables
    - Configure ARRAY column for tags
    - _Requirements: 1_

- [ ] 4. Implement variable detection service
  - [ ] 4.1 Create `app/services/variable_service.py`
    - Implement regex pattern for `{{variable_name}}` (alphanumeric, underscore, hyphen)
    - Implement `extract_variables()` method that returns sorted unique list
    - Implement `validate_variable_name()` method
    - Handle edge cases: empty content, duplicate variables, invalid syntax
    - Write unit tests with pytest covering all edge cases
    - Test cases: single variable, multiple variables, duplicates, no variables, invalid syntax
    - _Requirements: 3_

- [ ] 5. Implement version history service
  - [ ] 5.1 Create `app/services/version_service.py`
    - Implement `save_version()` to snapshot current prompt state
    - Implement `get_versions()` to retrieve all versions (newest first)
    - Implement `get_version()` to retrieve specific version by number
    - Handle database operations with SQLAlchemy async sessions
    - Write unit tests for version creation and retrieval
    - _Requirements: 9_

- [ ] 6. Implement prompt CRUD operations
  - [ ] 6.1 Create `app/crud/prompt.py`
    - Implement `create()` with workspace_id and user_id scoping
    - Implement `get_by_id()` with workspace verification
    - Implement `get_multi()` with full-text search using PostgreSQL tsvector
    - Add tag filtering with array contains operator
    - Add sorting by name, created_at, updated_at
    - Add pagination with limit/offset
    - Implement `update()` with version increment
    - Implement `delete()` as soft-delete (set deleted_at)
    - Implement `get_all_tags()` using unnest and distinct
    - Write integration tests for all CRUD operations
    - _Requirements: 2, 7, 8_

- [ ] 7. Implement prompt service layer
  - [ ] 7.1 Create `app/services/prompt_service.py`
    - Implement `create_prompt()` that calls variable detection and CRUD
    - Implement `get_prompt()` with workspace scoping
    - Implement `list_prompts()` with all filters and pagination
    - Implement `update_prompt()` that saves version before updating
    - Implement `delete_prompt()` with workspace verification
    - Implement `duplicate_prompt()` that creates copy with "(Copy)" suffix
    - Implement `get_all_tags()` proxy to CRUD
    - Add error handling for not found cases
    - Write unit tests mocking CRUD layer
    - _Requirements: 2, 6, 9_

- [ ] 8. Create prompt API endpoints
  - [ ] 8.1 Create `app/api/v1/endpoints/prompts.py`
    - Implement `POST /` endpoint for creating prompts
    - Implement `GET /` endpoint with query params (search, tags, sort, limit, offset)
    - Implement `GET /tags` endpoint for fetching all unique tags
    - Implement `GET /{id}` endpoint for fetching single prompt
    - Implement `PATCH /{id}` endpoint for updating prompts
    - Implement `DELETE /{id}` endpoint for soft-deleting prompts
    - Implement `POST /{id}/duplicate` endpoint for duplicating prompts
    - Implement `GET /{id}/versions` endpoint for version history
    - Implement `GET /{id}/versions/{version}` endpoint for specific version
    - Add proper status codes (200, 201, 204, 400, 404)
    - Add OpenAPI documentation with summaries and descriptions
    - Use dependency injection for db, workspace_id, user_id
    - _Requirements: 2, 6, 9_

  - [ ] 8.2 Register prompts router in `app/api/v1/router.py`
    - Import prompts router
    - Include with `/prompts` prefix
    - _Requirements: 2_

- [ ] 9. Write backend integration tests
  - [ ] 9.1 Create `tests/api/test_prompts.py`
    - Test create prompt returns 201 with variables auto-detected
    - Test list prompts with no filters returns all prompts
    - Test list prompts with search query filters correctly
    - Test list prompts with tag filter (AND logic)
    - Test list prompts with pagination
    - Test get prompt by ID returns 200
    - Test get prompt by ID returns 404 for non-existent
    - Test update prompt increments version and creates version record
    - Test delete prompt soft-deletes (deleted_at set)
    - Test duplicate prompt creates copy with "(Copy)" suffix
    - Test get version history returns all versions
    - Test workspace isolation (user can't access other workspace prompts)
    - _Requirements: 2, 7, 8, 9_

- [ ] 10. Create frontend API client
  - [ ] 10.1 Create `frontend/lib/api/prompts.ts`
    - Define TypeScript interfaces: `Prompt`, `PromptListResponse`, `CreatePromptRequest`, `UpdatePromptRequest`, `PromptQueryParams`
    - Implement `promptsApi.list()` with query params
    - Implement `promptsApi.get(id)`
    - Implement `promptsApi.create(data)`
    - Implement `promptsApi.update(id, data)`
    - Implement `promptsApi.delete(id)`
    - Implement `promptsApi.duplicate(id)`
    - Implement `promptsApi.getTags()`
    - Use existing `apiClient` wrapper for fetch calls
    - _Requirements: 2, 4_

- [ ] 11. Create React Query hooks
  - [ ] 11.1 Create `frontend/lib/hooks/use-prompts.ts`
    - Implement `usePrompts(params)` hook for listing prompts
    - Implement `usePrompt(id)` hook for fetching single prompt
    - Implement `useCreatePrompt()` mutation hook with toast on success/error
    - Implement `useUpdatePrompt()` mutation hook with cache invalidation
    - Implement `useDeletePrompt()` mutation hook
    - Implement `useDuplicatePrompt()` mutation hook
    - Implement `useTags()` hook for fetching all tags
    - Configure proper query keys for cache management
    - Add optimistic updates for better UX
    - _Requirements: 4, 5, 6_

- [ ] 12. Create variable highlighting utility
  - [ ] 12.1 Create `frontend/lib/utils/variable-highlight.ts`
    - Implement `extractVariables(content)` function using regex
    - Implement `highlightVariables(content)` function that returns React nodes
    - Return text parts and highlighted variable spans
    - Use Tailwind classes for styling (blue-600, bg-blue-50)
    - Write tests for variable extraction edge cases
    - _Requirements: 5_

- [ ] 13. Build Prompt List page
  - [ ] 13.1 Create `frontend/app/(dashboard)/prompts/page.tsx`
    - Implement page component with "My Prompts" heading
    - Add search bar at top with debounced input (300ms)
    - Add view toggle (grid/list) with state persistence
    - Add filter controls (tags dropdown, sort dropdown)
    - Add "New Prompt" button (top-right, primary style)
    - Use `usePrompts()` hook with search and filter params
    - Show loading skeleton while fetching
    - Show empty state when no prompts exist
    - Render prompt cards in responsive grid (3 cols desktop, 2 tablet, 1 mobile)
    - Add pagination controls if total > limit
    - _Requirements: 4, 11_

- [ ] 14. Build Prompt Card component
  - [ ] 14.1 Create `frontend/app/(dashboard)/prompts/components/PromptCard.tsx`
    - Display prompt name (truncate to 2 lines with ellipsis)
    - Display description (truncate to 3 lines)
    - Display tags (show max 3, "+N more" if additional)
    - Display model provider icon and model name
    - Display relative timestamp ("2 days ago")
    - Add hover effects and shadow
    - Add quick actions: Edit, Duplicate, Delete icons (shown on hover)
    - Make entire card clickable to navigate to detail view
    - Use Shadcn Card component
    - _Requirements: 4_

- [ ] 15. Build Search and Filter components
  - [ ] 15.1 Create `frontend/app/(dashboard)/prompts/components/SearchBar.tsx`
    - Input field with search icon
    - Debounced onChange (300ms)
    - Clear button when text present
    - Call parent's onSearch callback
    - _Requirements: 4, 7_

  - [ ] 15.2 Create `frontend/app/(dashboard)/prompts/components/TagFilter.tsx`
    - Dropdown using Shadcn Popover/Select
    - Fetch tags using `useTags()` hook
    - Display checkboxes for multi-select
    - Show selected tags as removable chips
    - Call parent's onTagsChange callback
    - _Requirements: 4, 8_

- [ ] 16. Build Prompt Editor component
  - [ ] 16.1 Create `frontend/app/(dashboard)/prompts/components/PromptEditor.tsx`
    - Create modal or drawer using Shadcn Dialog
    - Add form fields: name (required), description (optional), content (required, textarea)
    - Use React Hook Form with Zod validation
    - Add tag input with autocomplete from existing tags
    - Add model provider selector (OpenAI, Anthropic, Google)
    - Add model name selector (filtered by provider)
    - Show detected variables panel below content field (real-time, debounced 200ms)
    - Add Save and Cancel buttons
    - Call `useCreatePrompt()` or `useUpdatePrompt()` on submit
    - Show validation errors inline
    - Support both create and edit modes (based on props)
    - _Requirements: 5, 10_

  - [ ] 16.2 Add syntax highlighting for variables in content textarea
    - Overlay highlighted variables on textarea
    - Use `highlightVariables()` utility
    - Match textarea scrolling and positioning
    - _Requirements: 5_

- [ ] 17. Build Prompt Detail page
  - [ ] 17.1 Create `frontend/app/(dashboard)/prompts/[id]/page.tsx`
    - Use `usePrompt(id)` hook to fetch prompt data
    - Display large heading with prompt name
    - Display full description (not truncated)
    - Display all tags as chips
    - Display model provider logo and model name
    - Display created and updated timestamps
    - Display version number
    - Display full content with syntax highlighting
    - Add action buttons: Edit, Duplicate, Delete, Run (disabled in Sprint 2)
    - Show loading state while fetching
    - Show 404 error if prompt not found
    - _Requirements: 6_

  - [ ] 17.2 Implement Edit action
    - Open PromptEditor modal in edit mode
    - Pre-populate with existing data
    - _Requirements: 6_

  - [ ] 17.3 Implement Duplicate action
    - Call `useDuplicatePrompt()` mutation
    - Navigate to editor with duplicated data
    - _Requirements: 6_

  - [ ] 17.4 Implement Delete action
    - Show confirmation dialog using Shadcn AlertDialog
    - Display prompt name in confirmation message
    - Call `useDeletePrompt()` mutation on confirm
    - Navigate back to list on success
    - _Requirements: 6_

- [ ] 18. Build Version History component
  - [ ] 18.1 Create `frontend/app/(dashboard)/prompts/components/VersionHistory.tsx`
    - Display as sidebar or modal
    - Fetch versions using API endpoint
    - Show list of versions (newest first)
    - Display version number, timestamp, user who made change
    - Provide "View" action to see version details
    - Provide "Restore" action to revert to version
    - Show version details in read-only mode
    - Implement restore as creating new version with restored content
    - _Requirements: 9_

- [ ] 19. Add responsive design and accessibility
  - [ ] 19.1 Ensure responsive breakpoints work correctly
    - Desktop (>1024px): 3-column grid
    - Tablet (768-1024px): 2-column grid
    - Mobile (<768px): single-column list
    - Test all components at each breakpoint
    - _Requirements: 11_

  - [ ] 19.2 Add keyboard navigation support
    - Tab navigation between elements
    - Enter to activate buttons/links
    - Escape to close modals
    - Add visible focus indicators
    - _Requirements: 11_

  - [ ] 19.3 Add ARIA labels and semantic HTML
    - Add aria-label to icon buttons
    - Use semantic HTML (nav, main, article)
    - Announce dynamic content changes to screen readers
    - Test with screen reader
    - _Requirements: 11_

- [ ] 20. Add model provider configuration
  - [ ] 20.1 Create model provider constants
    - Define provider list: OpenAI, Anthropic, Google
    - Define models per provider:
      - OpenAI: gpt-4o, gpt-4o-mini, o1-preview, o1-mini
      - Anthropic: claude-sonnet-4, claude-opus-4, claude-haiku-4
      - Google: gemini-2.0-flash-exp, gemini-1.5-pro, gemini-1.5-flash
    - Add provider logos/icons
    - _Requirements: 10_

  - [ ] 20.2 Implement cascading model selector
    - Provider dropdown shows all providers with icons
    - Model dropdown filters by selected provider
    - Default to user's last used provider if available
    - _Requirements: 10_

- [ ] 21. End-to-end testing and polish
  - [ ] 21.1 Manual testing workflow
    - Create a new prompt with variables
    - Verify variables are auto-detected and displayed
    - Search for prompts by name and content
    - Filter by tags
    - Edit an existing prompt and verify version is created
    - Duplicate a prompt and verify copy is created
    - Delete a prompt and verify soft-delete
    - View version history
    - Test responsive design on mobile, tablet, desktop
    - Test keyboard navigation
    - _Requirements: All_

  - [ ] 21.2 Performance testing
    - Test with 100+ prompts to ensure list loads quickly
    - Test search performance with large content
    - Verify debouncing works correctly
    - Check for any memory leaks in React components
    - _Requirements: Performance constraints_

  - [ ] 21.3 Bug fixes and polish
    - Fix any bugs discovered during testing
    - Improve loading states
    - Add error boundaries for graceful error handling
    - Polish animations and transitions
    - Ensure consistent spacing and typography
    - _Requirements: All_

---

## Task Execution Guidelines

### Order of Execution

**Backend First (Tasks 1-9):**
1. Database schema and migrations (Task 1)
2. Models and schemas (Tasks 2-3)
3. Services (Tasks 4-5)
4. CRUD operations (Task 6)
5. Service layer (Task 7)
6. API endpoints (Task 8)
7. Backend tests (Task 9)

**Frontend Second (Tasks 10-21):**
1. API client and hooks (Tasks 10-11)
2. Utilities (Task 12)
3. List page and components (Tasks 13-15)
4. Editor component (Task 16)
5. Detail page (Task 17)
6. Version history (Task 18)
7. Model configuration (Task 20)
8. Responsive design and accessibility (Task 19)
9. Testing and polish (Task 21)

### Testing Approach

**Test-Driven Development:**
- Write unit tests before implementing services (Tasks 4, 5)
- Write integration tests after implementing API endpoints (Task 9)
- Manually test UI components as you build them

**Coverage Goals:**
- Backend services: 80%+ unit test coverage
- API endpoints: 100% integration test coverage
- Frontend: Manual testing + E2E tests (future sprint)

### Progress Tracking

Mark tasks complete by changing `[ ]` to `[x]` in this file as you complete them. For example:

```markdown
- [x] 1. Set up database schema and migrations
  - Created migrations for prompts and prompt_versions tables
  - Added all indexes and constraints
  - Verified schema locally
```

### Verification Steps

**After Each Task:**
1. Run the code to ensure it works
2. Run tests if applicable
3. Check API documentation at `/docs` (backend tasks)
4. Test in browser (frontend tasks)
5. Commit changes to git with descriptive message

**Daily Standup Questions:**
- What tasks did I complete yesterday?
- What tasks am I working on today?
- Are there any blockers?

---

## Dependencies

**External Dependencies:**
- Sprint 1 completed (authentication, database, layout)
- Supabase project accessible
- Development environment running

**Internal Dependencies:**
- Tasks 10-21 depend on Tasks 1-9 (backend API must exist)
- Task 16 depends on Task 12 (variable highlighting utility)
- Task 17 depends on Task 16 (uses editor component)
- Task 18 can be done in parallel with Tasks 16-17

---

## Success Criteria

Sprint 2 is complete when all tasks are marked `[x]` and the following acceptance criteria are met:

- [ ] Users can create prompts with name, description, content, tags, and model selection
- [ ] Variables are automatically detected from `{{variable}}` syntax
- [ ] Prompts display in grid/list view with search and filtering
- [ ] Users can edit prompts and version history is tracked
- [ ] Users can duplicate prompts
- [ ] Users can delete prompts (soft-delete)
- [ ] Full-text search works across name, description, content
- [ ] Tag filtering works with multi-select
- [ ] Model provider and model selection works for all providers
- [ ] UI is responsive on desktop, tablet, mobile
- [ ] No critical bugs or errors
- [ ] All backend tests passing
- [ ] API documentation complete at `/docs`

---

## Notes

- Focus on completing backend tasks first to unblock frontend development
- Use Shadcn/ui components for consistent styling
- Follow existing code patterns from Sprint 1
- Commit frequently with clear messages
- Ask for help if blocked on any task
- Version history UI (Task 18) can be simplified for MVP if time is tight

---

**Document Status:** Ready for Execution
**Sprint Start:** Week 2 of Phase 0
**Sprint Goal:** Functional Prompt Library with CRUD, search, and version history
**Owner:** Development Team
