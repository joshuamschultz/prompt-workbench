# Sprint 2: Prompt Library - Changelog

## [2.0.0] - 2025-10-16

### 🎯 Major Features Added

#### Prompt Management
- **CREATE** - Create prompts with name, description, content, and tags
- **READ** - View prompts in grid/list format with search and filtering
- **UPDATE** - Edit prompts with automatic version history tracking
- **DELETE** - Soft-delete prompts (recoverable)
- **DUPLICATE** - Copy prompts with one click

#### Variable System
- Auto-detection of `{{variable_name}}` syntax in prompt content
- Real-time variable preview in editor
- Support for alphanumeric characters, underscores, and hyphens
- Automatic deduplication and alphabetical sorting

#### Search & Organization
- Full-text search across prompt name, description, and content
- PostgreSQL tsvector-based search with relevance ranking
- Tag-based filtering with multi-select support
- Sort by: name, created date, updated date
- Pagination support (50 results per page default)

#### Version History
- Automatic version tracking on every update
- Complete snapshot of prompt state per version
- Version browsing and restore capabilities
- Audit trail with user attribution

### 🏗️ Architecture

#### Backend (FastAPI)
```
app/
├── api/v1/endpoints/
│   └── prompts.py          # REST API endpoints
├── crud/
│   └── prompt.py           # Database operations
├── models/
│   └── prompt.py           # Pydantic request/response models
├── schemas/
│   └── prompt.py           # SQLAlchemy ORM models
└── services/
    ├── prompt_service.py   # Business logic
    ├── variable_service.py # Variable detection
    └── version_service.py  # Version history
```

#### Frontend (Next.js 14)
```
frontend/
├── app/(dashboard)/prompts/
│   └── page.tsx              # Prompt list page
├── components/prompts/
│   ├── prompt-card.tsx       # Prompt display card
│   └── prompt-editor-modal.tsx # Create/edit modal
├── lib/
│   ├── api/prompts.ts        # API client
│   ├── hooks/use-prompts.ts  # React Query hooks
│   └── utils/variable-highlight.ts # Variable syntax highlighting
```

### 🗄️ Database Changes

#### New Tables
```sql
-- Prompts table
CREATE TABLE prompts (
    id UUID PRIMARY KEY,
    workspace_id UUID NOT NULL,
    user_id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    content TEXT NOT NULL,
    tags TEXT[],
    variables JSONB DEFAULT '[]',
    version INTEGER DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Version history table
CREATE TABLE prompt_versions (
    id UUID PRIMARY KEY,
    prompt_id UUID NOT NULL,
    version INTEGER NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    content TEXT NOT NULL,
    tags TEXT[],
    variables JSONB DEFAULT '[]',
    updated_by UUID NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE
);
```

#### Indexes Created
- `idx_prompts_workspace` - Fast workspace-scoped queries
- `idx_prompts_user` - User filtering
- `idx_prompts_tags` (GIN) - Efficient tag searches
- `idx_prompts_updated_at` - Sorting by update time
- `idx_prompts_search` (GIN tsvector) - Full-text search
- `idx_prompt_versions_prompt` - Version history lookup

### 🔄 Breaking Changes

#### Model Selection Removed from Prompts
**Migration:** `c97f9af6b046_remove_model_provider_and_model_name.py`

**What Changed:**
- Removed `model_provider` column from `prompts` table
- Removed `model_name` column from `prompts` table
- Removed `model_provider` and `model_name` from `prompt_versions` table
- Removed `ModelProvider` enum from backend
- Updated all API request/response models

**Why:**
- Prompts are now pure templates, reusable across any model
- Model selection moved to workflow node level (Sprint 3+)
- Better separation of concerns: prompts define WHAT, nodes define HOW
- Enables A/B testing same prompt across different models

**Migration Path:**
```python
# No data migration needed - columns were empty in development
# For production: backup model preferences at workflow level
```

### 📝 API Endpoints

#### Prompts API (`/api/v1/prompts`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/` | Create new prompt |
| GET | `/` | List prompts (with search/filter) |
| GET | `/{id}` | Get single prompt |
| PATCH | `/{id}` | Update prompt |
| DELETE | `/{id}` | Delete prompt (soft) |
| POST | `/{id}/duplicate` | Duplicate prompt |
| GET | `/tags` | Get all unique tags |
| GET | `/{id}/versions` | Get version history |
| GET | `/{id}/versions/{version}` | Get specific version |

### 🎨 UI Components

#### New Shadcn/ui Components
- Badge - Tag display
- Card - Prompt cards
- Dialog - Modal dialogs
- Select - Dropdowns
- Textarea - Multi-line input

#### Custom Components
- PromptCard - Displays prompt with metadata
- PromptEditorModal - Create/edit prompts
- Variable highlighting in editor

### ⚡ Performance Optimizations

- PostgreSQL GIN indexes for tags and full-text search
- React Query caching for API responses
- Debounced search (300ms) and variable detection (200ms)
- Optimistic updates for better UX
- Pagination to handle large prompt libraries

### 🔒 Security

- All endpoints require authentication
- Workspace-scoped data access (users can only see their workspace prompts)
- Soft-delete prevents accidental data loss
- Input validation with Pydantic
- SQL injection prevention via SQLAlchemy ORM
- XSS protection in frontend

### 📦 Dependencies Added

#### Backend
```
email-validator
supabase
python-jose[cryptography]
```

#### Frontend
(All dependencies were already in place from Sprint 1)

### 🐛 Bug Fixes
- N/A (initial implementation)

### 📚 Documentation

#### New Documents
- `requirements.md` (updated) - Removed model selection requirements
- `design.md` - Complete system design
- `tasks.md` - Implementation task list
- `SPRINT2_COMPLETION_SUMMARY.md` - Completion status
- `CHANGELOG.md` - This file

#### Updated Documents
- Requirements updated to reflect architectural changes
- Design documents to remove model selection

### ⚠️ Known Issues

1. **Backend Startup** - Missing Python dependencies need to be installed
2. **Integration Tests** - Not implemented (blocked by test setup)
3. **Detail Page** - Exists but needs verification
4. **Version History UI** - Backend complete, frontend needs polish

### 🔮 Future Enhancements (Not in Scope)

- Prompt templates library
- Prompt sharing between workspaces
- Bulk operations (multi-select delete, tag)
- Prompt favorites/starring
- Export/import prompts
- Rich text editor with markdown support
- Prompt usage analytics
- AI-powered prompt suggestions

---

## Migration Guide

### From Sprint 1 to Sprint 2

#### Backend
```bash
# Install new dependencies
pip install email-validator supabase python-jose[cryptography]

# Run database migrations
cd backend
alembic upgrade head

# Start server
python -m uvicorn app.main:app --port 8000
```

#### Frontend
```bash
# No changes needed - all dependencies from Sprint 1
cd frontend
npm run dev
```

#### Database
```bash
# Migrations run automatically with alembic upgrade head
# No manual SQL needed
```

### Breaking API Changes

#### Request Models
**Before:**
```json
{
  "name": "My Prompt",
  "content": "...",
  "model_provider": "openai",
  "model_name": "gpt-4o"
}
```

**After:**
```json
{
  "name": "My Prompt",
  "content": "..."
}
```

#### Response Models
**Before:**
```json
{
  "id": "...",
  "name": "My Prompt",
  "model_provider": "openai",
  "model_name": "gpt-4o",
  ...
}
```

**After:**
```json
{
  "id": "...",
  "name": "My Prompt",
  ...
}
```

---

## Contributors

- Claude (Primary Developer)
- User feedback and architectural guidance

---

## Sprint Timeline

- **Start Date:** October 14, 2025
- **End Date:** October 16, 2025
- **Duration:** 3 days
- **Story Points:** 50-60 hours estimated

---

**Next Sprint:** Sprint 3 - Prompt Execution & Workflow Builder
