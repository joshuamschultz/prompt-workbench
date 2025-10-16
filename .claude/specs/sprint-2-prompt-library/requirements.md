# Requirements Document
# Sprint 2: Prompt Library

**Version:** 1.0
**Sprint Duration:** Week 2 (Phase 0 - Foundation & Local MVP)
**Status:** Draft

---

## Introduction

Sprint 2 implements the core Prompt Library functionality, enabling users to create, organize, search, and manage their AI prompts. This sprint builds upon the authentication foundation from Sprint 1 and delivers the first user-facing value: the ability to save and organize prompts with variables and metadata.

The Prompt Library is the central feature of the application, serving as the foundation for all prompt-based workflows. By the end of this sprint, users should be able to create prompts, add variables using `{{variable}}` syntax, tag and categorize prompts, search their library, and view version history.

### Scope
- Prompt CRUD operations (Create, Read, Update, Delete)
- Variable detection and parsing (`{{variable_name}}` syntax)
- Tagging system for organization
- Full-text search across prompts
- Version history tracking
- Prompt duplication

### Out of Scope
- Prompt execution (Sprint 3)
- Model/provider selection (handled at workflow node level in Sprint 3+)
- Snippet system (Sprint 4)
- Flow builder (Phase 1)
- Team sharing (Phase 1)
- Bulk operations
- Advanced filtering

---

## Requirements

### 1. Prompt Data Model

**User Story:** As a developer, I need a well-defined prompt data structure, so that I can store and manage all prompt-related information consistently.

#### Acceptance Criteria

1. WHEN a prompt is created THEN the system SHALL store the following fields:
   - `id` (UUID, primary key)
   - `workspace_id` (UUID, foreign key to workspaces)
   - `user_id` (UUID, foreign key to users, owner)
   - `name` (string, max 255 characters, required)
   - `description` (text, optional)
   - `content` (text, required, the actual prompt text)
   - `tags` (array of strings)
   - `variables` (JSON array, auto-detected from content)
   - `created_at` (timestamp)
   - `updated_at` (timestamp)
   - `version` (integer, increments on each update)

   NOTE: Model selection is handled at the workflow node level, not at the prompt level

2. WHEN the prompt content contains `{{variable_name}}` THEN the system SHALL:
   - Extract all variable names automatically
   - Store them in the `variables` field as JSON array
   - Validate variable names (alphanumeric, underscores, hyphens only)

3. WHEN a prompt is updated THEN the system SHALL:
   - Increment the `version` field
   - Update the `updated_at` timestamp
   - Re-parse variables from the updated content

4. IF a prompt name exceeds 255 characters THEN the system SHALL return a 400 Bad Request error.

5. IF prompt content is empty THEN the system SHALL return a 400 Bad Request error with message "Content cannot be empty".

---

### 2. Prompt CRUD API Endpoints

**User Story:** As a frontend developer, I need REST API endpoints for prompt management, so that I can build the prompt library UI.

#### Acceptance Criteria

1. WHEN `POST /api/v1/prompts` is called with valid data THEN the system SHALL:
   - Accept JSON body: `{"name": string, "description": string?, "content": string, "tags": string[]?}`
   - Validate all required fields
   - Auto-detect variables from content
   - Create prompt in the user's current workspace
   - Return 201 Created with prompt object including auto-generated `id`, `created_at`, `variables`

2. WHEN `GET /api/v1/prompts` is called THEN the system SHALL:
   - Require valid authentication token
   - Return all prompts in user's current workspace
   - Support query parameters:
     - `search` (string): full-text search on name, description, content
     - `tags` (comma-separated string): filter by tags
     - `sort` (string): sort by `created_at`, `updated_at`, `name` (default: `updated_at` desc)
     - `limit` (integer, default 50, max 100)
     - `offset` (integer, default 0)
   - Return 200 OK with array of prompt objects and pagination metadata

3. WHEN `GET /api/v1/prompts/{id}` is called THEN the system SHALL:
   - Verify the prompt belongs to user's workspace
   - Return 200 OK with full prompt object
   - Return 404 Not Found if prompt doesn't exist or user doesn't have access

4. WHEN `PATCH /api/v1/prompts/{id}` is called THEN the system SHALL:
   - Accept partial JSON update (any combination of: name, description, content, tags, model_provider, model_name)
   - Verify the prompt belongs to user's workspace
   - Increment version number
   - Re-detect variables if content changed
   - Save previous version to version history
   - Return 200 OK with updated prompt object

5. WHEN `DELETE /api/v1/prompts/{id}` is called THEN the system SHALL:
   - Verify the prompt belongs to user's workspace
   - Soft-delete the prompt (set `deleted_at` timestamp)
   - Preserve in database for potential recovery
   - Return 204 No Content

6. IF any endpoint is called without authentication THEN the system SHALL return 401 Unauthorized.

7. IF a user tries to access/modify a prompt outside their workspace THEN the system SHALL return 403 Forbidden.

---

### 3. Variable Detection Service

**User Story:** As a user, I want the system to automatically detect variables in my prompts, so that I don't have to manually declare them.

#### Acceptance Criteria

1. WHEN prompt content is analyzed THEN the system SHALL:
   - Use regex pattern to find all `{{variable_name}}` occurrences
   - Extract unique variable names
   - Store variable names in alphabetical order
   - Return array of variable names

2. WHEN a variable has valid syntax THEN the system SHALL accept:
   - Lowercase letters: `{{topic}}`
   - Uppercase letters: `{{TOPIC}}`
   - Numbers: `{{topic1}}`
   - Underscores: `{{user_name}}`
   - Hyphens: `{{user-name}}`
   - Mixed: `{{Product_Type_2}}`

3. WHEN a variable has invalid syntax THEN the system SHALL ignore:
   - Empty braces: `{{}}`
   - Single braces: `{variable}`
   - Triple braces: `{{{variable}}}`
   - Special characters: `{{user@email}}`
   - Spaces: `{{user name}}`

4. WHEN duplicate variables exist THEN the system SHALL:
   - Store each unique variable name only once
   - Example: `{{name}}` appears 3 times → stored as `["name"]`

5. WHEN nested variables exist THEN the system SHALL:
   - Extract outer variable only (no nesting supported in MVP)
   - Example: `{{outer_{{inner}}}}` → treated as malformed, ignored

6. WHEN content is updated THEN the system SHALL:
   - Re-run variable detection
   - Update the variables array with new findings
   - Remove variables that no longer appear in content

---

### 4. Prompt List View (Frontend)

**User Story:** As a user, I want to see all my saved prompts in an organized list, so that I can easily find and manage them.

#### Acceptance Criteria

1. WHEN the prompt library page loads THEN the system SHALL display:
   - Page title: "My Prompts"
   - Search bar at the top
   - Filter/sort controls
   - Grid or list view toggle
   - "New Prompt" button (primary action, top-right)
   - Loading skeleton while fetching data

2. WHEN prompts are displayed in grid view THEN the system SHALL show:
   - Prompt card with:
     - Name (truncated to 2 lines)
     - Description (truncated to 3 lines)
     - Tags (max 3 visible, "+2 more" if additional)
     - Model provider icon and name
     - Last updated timestamp (relative: "2 days ago")
     - Quick actions: Edit, Duplicate, Delete icons
   - Cards in 2-3 column responsive grid

3. WHEN prompts are displayed in list view THEN the system SHALL show:
   - Table with columns: Name, Tags, Model, Updated, Actions
   - Sortable column headers
   - Compact row height
   - Hover effects for row selection

4. WHEN no prompts exist THEN the system SHALL display:
   - Empty state illustration
   - Message: "You haven't created any prompts yet"
   - "Create Your First Prompt" button
   - Optional: Link to template library (future feature)

5. WHEN a user searches prompts THEN the system SHALL:
   - Search as user types (debounced 300ms)
   - Highlight matching text in results
   - Show result count: "12 prompts found"
   - Display "No results found" if query matches nothing

6. WHEN a user filters by tags THEN the system SHALL:
   - Show tag filter dropdown
   - Display all unique tags across user's prompts
   - Support multi-tag selection (AND logic)
   - Show active filters with "X" to remove

7. WHEN a user sorts prompts THEN the system SHALL:
   - Provide sort options: Name (A-Z), Recently Updated, Recently Created, Most Used (future)
   - Apply sort immediately
   - Persist sort preference in session storage

---

### 5. Prompt Editor Component

**User Story:** As a user, I want a powerful editor to create and modify my prompts with syntax highlighting and real-time variable detection.

#### Acceptance Criteria

1. WHEN the prompt editor opens THEN the system SHALL display:
   - Modal or full-page editor layout
   - Name input field (required)
   - Description textarea (optional)
   - Content textarea (required, expanding)
   - Tag input with autocomplete
   - Model provider selector dropdown
   - Model name selector dropdown (filtered by provider)
   - Variable preview panel
   - Action buttons: Save, Cancel

2. WHEN a user types in the content field THEN the system SHALL:
   - Provide syntax highlighting for `{{variables}}`
   - Use monospace font for code-like feel
   - Support tab key for indentation (insert 2 spaces)
   - Auto-grow textarea height as content increases
   - Support keyboard shortcuts: Cmd/Ctrl+S to save

3. WHEN variables are detected in content THEN the system SHALL:
   - Display variable preview panel below editor
   - List all detected variables with labels
   - Update in real-time as user types (debounced 200ms)
   - Show message "No variables detected" if none found

4. WHEN a user adds tags THEN the system SHALL:
   - Show tag input with autocomplete
   - Suggest existing tags from user's library
   - Allow custom tag creation by typing and pressing Enter
   - Display tags as removable chips below input
   - Limit tag length to 30 characters

5. WHEN a user selects a model provider THEN the system SHALL:
   - Load available models for that provider
   - Display model options: "OpenAI: GPT-4o, GPT-4o-mini, o1-preview, o1-mini"
   - Show provider logo/icon for visual clarity
   - Default to previously used provider if available

6. WHEN a user saves a prompt THEN the system SHALL:
   - Validate required fields (name, content)
   - Show validation errors inline
   - Disable save button while saving (loading state)
   - Call POST or PATCH API endpoint
   - Display success toast: "Prompt saved successfully"
   - Close editor and refresh prompt list

7. WHEN a user cancels editing THEN the system SHALL:
   - Show confirmation dialog if unsaved changes exist
   - Discard changes and close editor without confirmation if no changes made

8. IF the editor is in edit mode (existing prompt) THEN the system SHALL:
   - Pre-populate all fields with existing data
   - Change save button text to "Update Prompt"
   - Display version number: "Version 3"

---

### 6. Prompt Detail View

**User Story:** As a user, I want to view the full details of a prompt, so that I can review it before editing or running it.

#### Acceptance Criteria

1. WHEN a user clicks on a prompt card THEN the system SHALL:
   - Navigate to prompt detail page or open detail modal
   - Display full prompt information:
     - Name (large heading)
     - Description (if present)
     - Tags (all tags visible)
     - Model provider and model name with icons
     - Created date and last updated date
     - Version number
     - Full content with syntax highlighting

2. WHEN the detail view loads THEN the system SHALL display action buttons:
   - "Edit" button (opens editor)
   - "Duplicate" button (copies prompt to new)
   - "Delete" button (shows confirmation)
   - "Run" button (disabled in Sprint 2, enabled in Sprint 3)

3. WHEN a user clicks "Duplicate" THEN the system SHALL:
   - Create a copy of the prompt with name: "[Original Name] (Copy)"
   - Open the editor with duplicated data
   - Allow user to modify before saving
   - Assign new ID and reset version to 1

4. WHEN a user clicks "Delete" THEN the system SHALL:
   - Show confirmation dialog: "Are you sure you want to delete '[Prompt Name]'?"
   - Include "Cancel" and "Delete" buttons
   - Call DELETE endpoint on confirmation
   - Show success toast: "Prompt deleted"
   - Navigate back to prompt list

---

### 7. Full-Text Search Implementation

**User Story:** As a user, I want to search my prompts by name, description, or content, so that I can quickly find what I need.

#### Acceptance Criteria

1. WHEN the search query is submitted THEN the system SHALL:
   - Use PostgreSQL full-text search (tsvector)
   - Search across: name, description, content fields
   - Rank results by relevance
   - Return matches case-insensitive

2. WHEN multiple search terms are provided THEN the system SHALL:
   - Treat as AND query (all terms must match)
   - Example: "blog post" finds prompts with both "blog" AND "post"

3. WHEN search query is empty THEN the system SHALL:
   - Return all prompts (no filtering)
   - Apply tag filters and sort if specified

4. WHEN search results are returned THEN the system SHALL:
   - Highlight matching terms in results (frontend)
   - Display result count
   - Apply pagination (50 results per page)

---

### 8. Tagging System

**User Story:** As a user, I want to organize my prompts with tags, so that I can categorize and filter them efficiently.

#### Acceptance Criteria

1. WHEN a tag is added to a prompt THEN the system SHALL:
   - Store tags as an array in the prompt record
   - Convert to lowercase for consistency
   - Trim whitespace
   - Prevent duplicate tags on the same prompt

2. WHEN a user views all available tags THEN the system SHALL:
   - Query distinct tags across all user's prompts
   - Return tags sorted alphabetically
   - Include usage count per tag (future: show tag popularity)

3. WHEN a tag filter is applied THEN the system SHALL:
   - Filter prompts to show only those with ALL selected tags (AND logic)
   - Example: tags=["content", "marketing"] → show prompts with both tags

4. WHEN a tag is deleted from a prompt THEN the system SHALL:
   - Remove tag from the prompt's tag array
   - Update the prompt record
   - Not delete the tag from other prompts

---

### 9. Version History System

**User Story:** As a user, I want to track changes to my prompts over time, so that I can review and restore previous versions if needed.

#### Acceptance Criteria

1. WHEN a prompt is updated THEN the system SHALL:
   - Save the previous version to `prompt_versions` table before updating
   - Store: version number, content, name, description, tags, model_provider, model_name, updated_at, updated_by
   - Increment the version number on the main prompt record

2. WHEN a user views version history THEN the system SHALL:
   - Display list of all versions (newest first)
   - Show: version number, timestamp, user who made the change
   - Provide "View" action to see version details

3. WHEN a user views a specific version THEN the system SHALL:
   - Display version details in read-only mode
   - Show content with syntax highlighting
   - Provide "Restore This Version" button

4. WHEN a user restores a previous version THEN the system SHALL:
   - Create a new version with the restored content
   - Increment version number (restoration is a new version, not a rollback)
   - Update main prompt record with restored data
   - Show confirmation toast: "Version X restored successfully"

5. WHEN version history is empty (new prompt) THEN the system SHALL:
   - Show message: "No version history yet. History will be created after the first edit."

---

### 10. Model Provider & Model Selection

**User Story:** As a user, I want to select which AI model to use for each prompt, so that I can choose the best model for the task.

#### Acceptance Criteria

1. WHEN model providers are displayed THEN the system SHALL show:
   - OpenAI (logo, name)
   - Anthropic (logo, name)
   - Google (logo, name)

2. WHEN OpenAI is selected THEN the system SHALL offer models:
   - GPT-4o
   - GPT-4o-mini
   - o1-preview
   - o1-mini

3. WHEN Anthropic is selected THEN the system SHALL offer models:
   - claude-sonnet-4
   - claude-opus-4
   - claude-haiku-4

4. WHEN Google is selected THEN the system SHALL offer models:
   - gemini-2.0-flash-exp
   - gemini-1.5-pro
   - gemini-1.5-flash

5. WHEN a model is selected THEN the system SHALL:
   - Store both provider and model name
   - Display model in prompt card/list
   - Use this model for execution (Sprint 3)

6. IF user hasn't set up API keys for a provider (Sprint 3) THEN the system SHALL:
   - Still allow model selection in Sprint 2
   - Show warning message when trying to run (Sprint 3)

---

### 11. Responsive Design & Accessibility

**User Story:** As a user, I want the prompt library to work well on different screen sizes and be accessible, so that I can use it on any device.

#### Acceptance Criteria

1. WHEN the app is viewed on desktop (>1024px) THEN the system SHALL:
   - Display 3-column grid view
   - Show full sidebar navigation
   - Display all UI elements without scrolling (where possible)

2. WHEN the app is viewed on tablet (768px-1024px) THEN the system SHALL:
   - Display 2-column grid view
   - Collapse sidebar to icons only
   - Maintain full functionality

3. WHEN the app is viewed on mobile (<768px) THEN the system SHALL:
   - Display single-column list view
   - Use hamburger menu for navigation
   - Stack form fields vertically
   - Use full-screen modals for editor

4. WHEN using keyboard navigation THEN the system SHALL:
   - Support Tab to navigate between elements
   - Support Enter to activate buttons/links
   - Support Escape to close modals
   - Show clear focus indicators

5. WHEN using screen readers THEN the system SHALL:
   - Provide descriptive ARIA labels
   - Announce dynamic content changes
   - Support semantic HTML structure

---

## Edge Cases & Constraints

### Edge Cases

1. **Variable Naming Conflicts**: If variable names are similar (e.g., `{{name}}` and `{{Name}}`), treat as separate variables (case-sensitive).

2. **Very Long Prompts**: If content exceeds 50,000 characters, show warning but allow save. Consider adding hard limit at 100,000 characters.

3. **Special Characters in Variables**: If `{{variable}}` contains emoji or special chars, ignore and don't extract as variable.

4. **Rapid Consecutive Updates**: If user saves multiple times rapidly, ensure version history doesn't create excessive entries (debounce saves).

5. **Tag Explosion**: If user has >100 unique tags, consider pagination or search in tag filter dropdown.

6. **Deleted Prompts**: Soft-deleted prompts should not appear in search results or lists.

### Constraints

1. **Performance Constraints**:
   - Prompt list should load <500ms for libraries up to 1,000 prompts
   - Search results should appear <300ms
   - Variable detection should process <100ms for prompts up to 10,000 characters

2. **Data Constraints**:
   - Maximum prompt name length: 255 characters
   - Maximum prompt content length: 100,000 characters
   - Maximum tags per prompt: 20
   - Maximum tag length: 30 characters

3. **Database Constraints**:
   - Full-text search index on: name, description, content
   - Index on: workspace_id, user_id, created_at, updated_at
   - Index on: tags (GIN index for array queries)

4. **UI Constraints**:
   - Prompt cards truncate name at 2 lines
   - Prompt cards truncate description at 3 lines
   - Grid view shows maximum 3 tags, others hidden with "+N more"
   - Search input debounce: 300ms
   - Variable preview update debounce: 200ms

---

## Success Criteria

Sprint 2 is considered successful when:

1. ✅ Users can create new prompts with name, description, content, tags, and model selection
2. ✅ Variables are automatically detected from `{{variable}}` syntax
3. ✅ Prompts are displayed in grid/list view with search and filter capabilities
4. ✅ Users can edit existing prompts and see version history
5. ✅ Users can duplicate prompts
6. ✅ Users can delete prompts with confirmation
7. ✅ Full-text search works across name, description, and content
8. ✅ Tag filtering works correctly
9. ✅ Model provider and model selection works for all three providers
10. ✅ UI is responsive on desktop, tablet, and mobile
11. ✅ No critical bugs or performance issues
12. ✅ All acceptance criteria are met

---

## Dependencies

### External Dependencies
- Sprint 1 completed (authentication, database, basic layout)
- Shadcn/ui components installed
- Supabase database accessible

### Internal Dependencies
- Authentication system working
- User workspace assignment working
- Database migrations applied

### Blocking Items
- None (Sprint 1 provides all necessary foundation)

---

## Estimated Effort

**Total Sprint Effort:** 50-60 hours

**Breakdown by Area:**
- Backend API (CRUD, search, version history): 20-25 hours
- Frontend components (list, editor, detail views): 20-25 hours
- Variable detection service: 5 hours
- Testing & bug fixes: 5-10 hours

**Timeline:** Week 2 of Phase 0 (4 weeks total for Phase 0)

---

## Notes

- Variable execution will be implemented in Sprint 3; this sprint only detects and stores them
- Snippet system (`@snippet`) will be added in Sprint 4
- Team sharing and collaboration features are deferred to Phase 1
- Model provider API keys are stored in Sprint 3; this sprint only handles model selection metadata
- Version history is stored but diff view will be enhanced in later sprints

---

**Document Status:** Ready for Review
**Next Step:** Design document creation (after approval)
**Owner:** Development Team
