# Design Document
# Sprint 2: Prompt Library

**Version:** 1.0
**Sprint Duration:** Week 2 (Phase 0 - Foundation & Local MVP)
**Status:** Draft

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Database Design](#database-design)
4. [Backend Components](#backend-components)
5. [Frontend Components](#frontend-components)
6. [API Design](#api-design)
7. [Variable Detection System](#variable-detection-system)
8. [Search Implementation](#search-implementation)
9. [Version History](#version-history)
10. [Error Handling](#error-handling)
11. [Testing Strategy](#testing-strategy)

---

## Overview

### Feature Summary

Sprint 2 implements the Prompt Library, which is the core feature enabling users to create, manage, search, and organize their AI prompts. This feature provides a foundation for all prompt-based workflows in the application.

### Key Capabilities

1. **Prompt Management**: Create, read, update, delete prompts with rich metadata
2. **Variable Detection**: Automatic extraction of `{{variable}}` placeholders
3. **Organization**: Tag-based categorization and full-text search
4. **Version History**: Track changes over time with restore capability
5. **Model Selection**: Choose AI provider and model per prompt
6. **Responsive UI**: Grid/list views with filtering and sorting

### System Boundaries

**In Scope:**
- Prompt CRUD operations
- Variable detection and storage
- Full-text search
- Tag management
- Version history tracking
- Model metadata storage

**Out of Scope:**
- Prompt execution (Sprint 3)
- Snippet injection (Sprint 4)
- Team sharing (Phase 1)
- API key management (Sprint 3)

---

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend (Next.js 14)"
        UI[Prompt Library UI]
        Editor[Prompt Editor]
        DetailView[Detail View]
        SearchBar[Search Component]
    end

    subgraph "Backend (FastAPI)"
        API[Prompts API Router]
        Service[Prompt Service]
        CRUD[Prompt CRUD]
        VariableService[Variable Detection Service]
        VersionService[Version History Service]
    end

    subgraph "Database (PostgreSQL)"
        PromptsTable[(prompts)]
        VersionsTable[(prompt_versions)]
        WorkspacesTable[(workspaces)]
    end

    UI --> API
    Editor --> API
    DetailView --> API
    SearchBar --> API

    API --> Service
    Service --> CRUD
    Service --> VariableService
    Service --> VersionService

    CRUD --> PromptsTable
    VersionService --> VersionsTable
    CRUD --> WorkspacesTable
```

### Component Interaction Flow

**Create Prompt Flow:**
```mermaid
sequenceDiagram
    participant User
    participant Editor
    participant API
    participant Service
    participant VariableDetection
    participant DB

    User->>Editor: Fill prompt form
    User->>Editor: Click Save
    Editor->>API: POST /api/v1/prompts
    API->>Service: create_prompt()
    Service->>VariableDetection: extract_variables(content)
    VariableDetection-->>Service: ["variable1", "variable2"]
    Service->>DB: INSERT prompt
    DB-->>Service: prompt record
    Service-->>API: PromptResponse
    API-->>Editor: 201 Created
    Editor-->>User: Success toast
```

**Update Prompt Flow:**
```mermaid
sequenceDiagram
    participant User
    participant Editor
    participant API
    participant Service
    participant VersionService
    participant VariableDetection
    participant DB

    User->>Editor: Modify prompt
    User->>Editor: Click Update
    Editor->>API: PATCH /api/v1/prompts/{id}
    API->>Service: update_prompt()
    Service->>DB: SELECT current version
    DB-->>Service: current prompt
    Service->>VersionService: save_version()
    VersionService->>DB: INSERT into prompt_versions
    Service->>VariableDetection: extract_variables()
    VariableDetection-->>Service: updated variables
    Service->>DB: UPDATE prompt (version++)
    DB-->>Service: updated prompt
    Service-->>API: PromptResponse
    API-->>Editor: 200 OK
    Editor-->>User: Success toast
```

### Technology Stack

**Backend:**
- **Framework**: FastAPI 0.109+
- **ORM**: SQLAlchemy 2.0+ (async)
- **Validation**: Pydantic v2
- **Database**: PostgreSQL 16 (via Supabase)
- **Migration**: Alembic

**Frontend:**
- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript (strict mode)
- **Styling**: TailwindCSS + Shadcn/ui
- **State**: React Query (TanStack Query)
- **Forms**: React Hook Form + Zod

---

## Database Design

### Schema Diagram

```mermaid
erDiagram
    workspaces ||--o{ prompts : contains
    prompts ||--o{ prompt_versions : has

    workspaces {
        uuid id PK
        string name
        timestamp created_at
    }

    prompts {
        uuid id PK
        uuid workspace_id FK
        uuid user_id FK
        string name
        text description
        text content
        string[] tags
        string model_provider
        string model_name
        json variables
        integer version
        timestamp created_at
        timestamp updated_at
        timestamp deleted_at
    }

    prompt_versions {
        uuid id PK
        uuid prompt_id FK
        integer version
        string name
        text description
        text content
        string[] tags
        string model_provider
        string model_name
        json variables
        uuid updated_by FK
        timestamp updated_at
    }
```

### Table Definitions

#### `prompts` Table

```sql
CREATE TABLE prompts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,

    -- Prompt content
    name VARCHAR(255) NOT NULL,
    description TEXT,
    content TEXT NOT NULL,

    -- Organization
    tags TEXT[] DEFAULT '{}',

    -- Model configuration
    model_provider VARCHAR(50) NOT NULL CHECK (model_provider IN ('openai', 'anthropic', 'google')),
    model_name VARCHAR(100) NOT NULL,

    -- Metadata
    variables JSONB DEFAULT '[]', -- Auto-detected from content
    version INTEGER DEFAULT 1,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE -- Soft delete
);

-- Indexes for performance
CREATE INDEX idx_prompts_workspace ON prompts(workspace_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_prompts_user ON prompts(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_prompts_tags ON prompts USING GIN(tags) WHERE deleted_at IS NULL;
CREATE INDEX idx_prompts_updated_at ON prompts(updated_at DESC) WHERE deleted_at IS NULL;

-- Full-text search index
CREATE INDEX idx_prompts_search ON prompts USING GIN(
    to_tsvector('english',
        COALESCE(name, '') || ' ' ||
        COALESCE(description, '') || ' ' ||
        COALESCE(content, '')
    )
) WHERE deleted_at IS NULL;

-- Updated_at trigger
CREATE TRIGGER update_prompts_updated_at
    BEFORE UPDATE ON prompts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
```

#### `prompt_versions` Table

```sql
CREATE TABLE prompt_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prompt_id UUID NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,

    -- Version information
    version INTEGER NOT NULL,

    -- Snapshot of prompt at this version
    name VARCHAR(255) NOT NULL,
    description TEXT,
    content TEXT NOT NULL,
    tags TEXT[] DEFAULT '{}',
    model_provider VARCHAR(50) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    variables JSONB DEFAULT '[]',

    -- Audit
    updated_by UUID NOT NULL REFERENCES auth.users(id),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Unique constraint: one version number per prompt
    CONSTRAINT unique_prompt_version UNIQUE (prompt_id, version)
);

-- Index for quick version lookups
CREATE INDEX idx_prompt_versions_prompt ON prompt_versions(prompt_id, version DESC);
```

### Data Model Rationale

**Design Decisions:**

1. **Soft Deletes**: `deleted_at` timestamp allows recovery and maintains referential integrity
2. **JSONB for Variables**: Flexible storage for variable metadata, supports indexing
3. **Array for Tags**: Native PostgreSQL array type with GIN index for efficient tag queries
4. **Version Integer**: Simple incrementing counter, sufficient for MVP
5. **Composite Index on Full-Text**: Covers name, description, and content for comprehensive search
6. **Separate Versions Table**: Prevents bloat in main table, enables historical queries

---

## Backend Components

### 1. Pydantic Models (`app/models/prompt.py`)

```python
"""
Pydantic models for prompt management.
"""

from uuid import UUID
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class ModelProvider(str, Enum):
    """Supported AI model providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"


class PromptBase(BaseModel):
    """Base prompt fields used in create/update."""
    name: str = Field(..., max_length=255, min_length=1)
    description: Optional[str] = None
    content: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)
    model_provider: ModelProvider
    model_name: str = Field(..., max_length=100)


class PromptCreate(PromptBase):
    """Request model for creating a new prompt."""

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v: List[str]) -> List[str]:
        """Validate and normalize tags."""
        # Limit to 20 tags
        if len(v) > 20:
            raise ValueError('Maximum 20 tags allowed')

        # Normalize: lowercase, trim, limit length
        normalized = []
        for tag in v:
            tag = tag.strip().lower()
            if len(tag) > 30:
                raise ValueError('Tag length cannot exceed 30 characters')
            if tag and tag not in normalized:  # Remove duplicates
                normalized.append(tag)

        return normalized


class PromptUpdate(BaseModel):
    """Request model for updating an existing prompt (partial)."""
    name: Optional[str] = Field(None, max_length=255, min_length=1)
    description: Optional[str] = None
    content: Optional[str] = Field(None, min_length=1)
    tags: Optional[List[str]] = None
    model_provider: Optional[ModelProvider] = None
    model_name: Optional[str] = Field(None, max_length=100)

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Validate and normalize tags."""
        if v is None:
            return None

        if len(v) > 20:
            raise ValueError('Maximum 20 tags allowed')

        normalized = []
        for tag in v:
            tag = tag.strip().lower()
            if len(tag) > 30:
                raise ValueError('Tag length cannot exceed 30 characters')
            if tag and tag not in normalized:
                normalized.append(tag)

        return normalized


class PromptResponse(PromptBase):
    """Response model for prompt."""
    id: UUID
    workspace_id: UUID
    user_id: UUID
    variables: List[str]
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "workspace_id": "123e4567-e89b-12d3-a456-426614174001",
                "user_id": "123e4567-e89b-12d3-a456-426614174002",
                "name": "Blog Post Generator",
                "description": "Generate engaging blog posts on any topic",
                "content": "Write a blog post about {{topic}} in a {{tone}} tone...",
                "tags": ["content", "marketing"],
                "model_provider": "openai",
                "model_name": "gpt-4o",
                "variables": ["topic", "tone"],
                "version": 1,
                "created_at": "2025-10-15T10:30:00Z",
                "updated_at": "2025-10-15T10:30:00Z"
            }
        }
    }


class PromptListResponse(BaseModel):
    """Response model for paginated prompt list."""
    prompts: List[PromptResponse]
    total: int
    limit: int
    offset: int


class PromptVersionResponse(BaseModel):
    """Response model for prompt version."""
    id: UUID
    prompt_id: UUID
    version: int
    name: str
    description: Optional[str]
    content: str
    tags: List[str]
    model_provider: ModelProvider
    model_name: str
    variables: List[str]
    updated_by: UUID
    updated_at: datetime

    model_config = {"from_attributes": True}
```

### 2. SQLAlchemy Schema (`app/schemas/prompt.py`)

```python
"""
SQLAlchemy ORM models for prompts.
"""

from sqlalchemy import Column, String, Text, Integer, DateTime, UUID, ARRAY, Index, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.base_class import Base


class Prompt(Base):
    """Prompt ORM model."""
    __tablename__ = "prompts"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    workspace_id = Column(UUID(as_uuid=True), nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)

    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    content = Column(Text, nullable=False)

    tags = Column(ARRAY(Text), default=list, server_default='{}')

    model_provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)

    variables = Column(JSONB, default=list, server_default='[]')
    version = Column(Integer, default=1, server_default='1')

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index('idx_prompts_workspace', 'workspace_id'),
        Index('idx_prompts_user', 'user_id'),
        Index('idx_prompts_tags', 'tags', postgresql_using='gin'),
        Index('idx_prompts_updated_at', 'updated_at'),
        CheckConstraint(
            "model_provider IN ('openai', 'anthropic', 'google')",
            name='check_model_provider'
        ),
    )


class PromptVersion(Base):
    """Prompt version history ORM model."""
    __tablename__ = "prompt_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    prompt_id = Column(UUID(as_uuid=True), nullable=False)

    version = Column(Integer, nullable=False)

    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    content = Column(Text, nullable=False)
    tags = Column(ARRAY(Text), default=list, server_default='{}')
    model_provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    variables = Column(JSONB, default=list, server_default='[]')

    updated_by = Column(UUID(as_uuid=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index('idx_prompt_versions_prompt', 'prompt_id', 'version'),
    )
```

### 3. CRUD Operations (`app/crud/prompt.py`)

```python
"""
CRUD operations for prompts.
"""

from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.dialects.postgresql import insert

from app.schemas.prompt import Prompt, PromptVersion
from app.models.prompt import PromptCreate, PromptUpdate


class PromptCRUD:
    """CRUD operations for prompts."""

    async def create(
        self,
        db: AsyncSession,
        prompt_in: PromptCreate,
        workspace_id: UUID,
        user_id: UUID,
        variables: List[str]
    ) -> Prompt:
        """Create a new prompt."""
        prompt = Prompt(
            workspace_id=workspace_id,
            user_id=user_id,
            name=prompt_in.name,
            description=prompt_in.description,
            content=prompt_in.content,
            tags=prompt_in.tags,
            model_provider=prompt_in.model_provider.value,
            model_name=prompt_in.model_name,
            variables=variables,
            version=1
        )

        db.add(prompt)
        await db.commit()
        await db.refresh(prompt)

        return prompt

    async def get_by_id(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID
    ) -> Optional[Prompt]:
        """Get prompt by ID (workspace-scoped)."""
        query = select(Prompt).where(
            and_(
                Prompt.id == prompt_id,
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        )

        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        db: AsyncSession,
        workspace_id: UUID,
        *,
        search: Optional[str] = None,
        tags: Optional[List[str]] = None,
        sort_by: str = "updated_at",
        sort_desc: bool = True,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[List[Prompt], int]:
        """
        Get multiple prompts with filtering and pagination.

        Returns:
            Tuple of (prompts list, total count)
        """
        # Base query
        query = select(Prompt).where(
            and_(
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        )

        # Count query (before pagination)
        count_query = select(func.count()).select_from(Prompt).where(
            and_(
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        )

        # Full-text search
        if search:
            search_filter = func.to_tsvector(
                'english',
                func.coalesce(Prompt.name, '') + ' ' +
                func.coalesce(Prompt.description, '') + ' ' +
                func.coalesce(Prompt.content, '')
            ).match(search)

            query = query.where(search_filter)
            count_query = count_query.where(search_filter)

        # Tag filtering (AND logic)
        if tags:
            query = query.where(Prompt.tags.contains(tags))
            count_query = count_query.where(Prompt.tags.contains(tags))

        # Sorting
        sort_column = getattr(Prompt, sort_by, Prompt.updated_at)
        if sort_desc:
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # Pagination
        query = query.limit(limit).offset(offset)

        # Execute queries
        result = await db.execute(query)
        prompts = result.scalars().all()

        count_result = await db.execute(count_query)
        total = count_result.scalar_one()

        return list(prompts), total

    async def update(
        self,
        db: AsyncSession,
        prompt: Prompt,
        prompt_update: PromptUpdate,
        variables: Optional[List[str]] = None
    ) -> Prompt:
        """Update a prompt."""
        update_data = prompt_update.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            if hasattr(prompt, field):
                if field == 'model_provider' and value:
                    setattr(prompt, field, value.value)
                else:
                    setattr(prompt, field, value)

        # Update variables if content changed
        if variables is not None:
            prompt.variables = variables

        # Increment version
        prompt.version += 1

        await db.commit()
        await db.refresh(prompt)

        return prompt

    async def delete(
        self,
        db: AsyncSession,
        prompt: Prompt
    ) -> None:
        """Soft-delete a prompt."""
        prompt.deleted_at = func.now()
        await db.commit()

    async def get_all_tags(
        self,
        db: AsyncSession,
        workspace_id: UUID
    ) -> List[str]:
        """Get all unique tags across workspace prompts."""
        query = select(func.unnest(Prompt.tags).label('tag')).where(
            and_(
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        ).distinct()

        result = await db.execute(query)
        tags = [row[0] for row in result.all()]

        return sorted(tags)


prompt_crud = PromptCRUD()
```

### 4. Variable Detection Service (`app/services/variable_service.py`)

```python
"""
Service for detecting and extracting variables from prompt content.
"""

import re
from typing import List


class VariableDetectionService:
    """Service for variable detection in prompts."""

    # Regex pattern: {{variable_name}}
    # Allows: letters, numbers, underscores, hyphens
    VARIABLE_PATTERN = re.compile(r'\{\{([a-zA-Z0-9_-]+)\}\}')

    def extract_variables(self, content: str) -> List[str]:
        """
        Extract all unique variables from content.

        Args:
            content: Prompt content text

        Returns:
            List of unique variable names (sorted alphabetically)

        Examples:
            >>> extract_variables("Hello {{name}}, welcome to {{city}}!")
            ['city', 'name']

            >>> extract_variables("{{topic}} - {{topic}} - {{tone}}")
            ['tone', 'topic']
        """
        if not content:
            return []

        # Find all matches
        matches = self.VARIABLE_PATTERN.findall(content)

        # Get unique variables (preserve case, remove duplicates)
        unique_vars = list(dict.fromkeys(matches))

        # Sort alphabetically (case-insensitive)
        unique_vars.sort(key=str.lower)

        return unique_vars

    def validate_variable_name(self, name: str) -> bool:
        """
        Validate if a variable name is valid.

        Args:
            name: Variable name to validate

        Returns:
            True if valid, False otherwise
        """
        if not name:
            return False

        # Must match pattern (alphanumeric, underscore, hyphen only)
        return bool(re.match(r'^[a-zA-Z0-9_-]+$', name))


variable_service = VariableDetectionService()
```

### 5. Version History Service (`app/services/version_service.py`)

```python
"""
Service for managing prompt version history.
"""

from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.schemas.prompt import Prompt, PromptVersion


class VersionHistoryService:
    """Service for prompt version history."""

    async def save_version(
        self,
        db: AsyncSession,
        prompt: Prompt,
        user_id: UUID
    ) -> PromptVersion:
        """
        Save current prompt state as a version.

        Args:
            db: Database session
            prompt: Current prompt to save
            user_id: User making the change

        Returns:
            Created version record
        """
        version = PromptVersion(
            prompt_id=prompt.id,
            version=prompt.version,
            name=prompt.name,
            description=prompt.description,
            content=prompt.content,
            tags=prompt.tags,
            model_provider=prompt.model_provider,
            model_name=prompt.model_name,
            variables=prompt.variables,
            updated_by=user_id
        )

        db.add(version)
        await db.commit()
        await db.refresh(version)

        return version

    async def get_versions(
        self,
        db: AsyncSession,
        prompt_id: UUID
    ) -> List[PromptVersion]:
        """
        Get all versions for a prompt (newest first).

        Args:
            db: Database session
            prompt_id: Prompt ID

        Returns:
            List of versions
        """
        query = select(PromptVersion).where(
            PromptVersion.prompt_id == prompt_id
        ).order_by(PromptVersion.version.desc())

        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_version(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        version: int
    ) -> PromptVersion:
        """Get specific version of a prompt."""
        query = select(PromptVersion).where(
            PromptVersion.prompt_id == prompt_id,
            PromptVersion.version == version
        )

        result = await db.execute(query)
        return result.scalar_one_or_none()


version_service = VersionHistoryService()
```

### 6. Prompt Service (`app/services/prompt_service.py`)

```python
"""
Business logic service for prompt management.
"""

from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.prompt import PromptCreate, PromptUpdate, PromptResponse, PromptListResponse
from app.crud.prompt import prompt_crud
from app.services.variable_service import variable_service
from app.services.version_service import version_service
from app.schemas.prompt import Prompt


class PromptService:
    """Service layer for prompt operations."""

    async def create_prompt(
        self,
        db: AsyncSession,
        prompt_in: PromptCreate,
        workspace_id: UUID,
        user_id: UUID
    ) -> PromptResponse:
        """Create a new prompt with variable detection."""
        # Extract variables
        variables = variable_service.extract_variables(prompt_in.content)

        # Create prompt
        prompt = await prompt_crud.create(
            db,
            prompt_in=prompt_in,
            workspace_id=workspace_id,
            user_id=user_id,
            variables=variables
        )

        return PromptResponse.model_validate(prompt)

    async def get_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID
    ) -> Optional[PromptResponse]:
        """Get prompt by ID."""
        prompt = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not prompt:
            return None

        return PromptResponse.model_validate(prompt)

    async def list_prompts(
        self,
        db: AsyncSession,
        workspace_id: UUID,
        search: Optional[str] = None,
        tags: Optional[List[str]] = None,
        sort_by: str = "updated_at",
        sort_desc: bool = True,
        limit: int = 50,
        offset: int = 0
    ) -> PromptListResponse:
        """List prompts with filtering and pagination."""
        prompts, total = await prompt_crud.get_multi(
            db,
            workspace_id=workspace_id,
            search=search,
            tags=tags,
            sort_by=sort_by,
            sort_desc=sort_desc,
            limit=limit,
            offset=offset
        )

        prompt_responses = [PromptResponse.model_validate(p) for p in prompts]

        return PromptListResponse(
            prompts=prompt_responses,
            total=total,
            limit=limit,
            offset=offset
        )

    async def update_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID,
        user_id: UUID,
        prompt_update: PromptUpdate
    ) -> Optional[PromptResponse]:
        """Update prompt and save version history."""
        # Get current prompt
        prompt = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not prompt:
            return None

        # Save current version before updating
        await version_service.save_version(db, prompt, user_id)

        # Extract variables if content changed
        variables = None
        if prompt_update.content:
            variables = variable_service.extract_variables(prompt_update.content)

        # Update prompt
        updated_prompt = await prompt_crud.update(
            db,
            prompt=prompt,
            prompt_update=prompt_update,
            variables=variables
        )

        return PromptResponse.model_validate(updated_prompt)

    async def delete_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID
    ) -> bool:
        """Soft-delete a prompt."""
        prompt = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not prompt:
            return False

        await prompt_crud.delete(db, prompt)
        return True

    async def duplicate_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID,
        user_id: UUID
    ) -> Optional[PromptResponse]:
        """Duplicate an existing prompt."""
        # Get original prompt
        original = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not original:
            return None

        # Create duplicate with modified name
        duplicate_data = PromptCreate(
            name=f"{original.name} (Copy)",
            description=original.description,
            content=original.content,
            tags=original.tags,
            model_provider=original.model_provider,
            model_name=original.model_name
        )

        return await self.create_prompt(db, duplicate_data, workspace_id, user_id)

    async def get_all_tags(
        self,
        db: AsyncSession,
        workspace_id: UUID
    ) -> List[str]:
        """Get all unique tags in workspace."""
        return await prompt_crud.get_all_tags(db, workspace_id)


prompt_service = PromptService()
```

---

## API Design

### Endpoints (`app/api/v1/endpoints/prompts.py`)

```python
"""
Prompts API endpoints.
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_workspace, get_current_user_id
from app.models.prompt import (
    PromptCreate,
    PromptUpdate,
    PromptResponse,
    PromptListResponse,
    PromptVersionResponse
)
from app.services.prompt_service import prompt_service
from app.services.version_service import version_service

router = APIRouter(tags=["prompts"])


@router.post(
    "/",
    response_model=PromptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new prompt"
)
async def create_prompt(
    prompt_in: PromptCreate,
    workspace_id: UUID = Depends(get_current_workspace),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Create a new prompt with automatic variable detection."""
    return await prompt_service.create_prompt(db, prompt_in, workspace_id, user_id)


@router.get(
    "/",
    response_model=PromptListResponse,
    summary="List prompts"
)
async def list_prompts(
    workspace_id: UUID = Depends(get_current_workspace),
    search: Optional[str] = Query(None, description="Full-text search query"),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    sort: str = Query("updated_at", description="Sort field: name, created_at, updated_at"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
) -> PromptListResponse:
    """List prompts with filtering, search, and pagination."""
    # Parse tags
    tag_list = None
    if tags:
        tag_list = [t.strip().lower() for t in tags.split(',') if t.strip()]

    return await prompt_service.list_prompts(
        db,
        workspace_id=workspace_id,
        search=search,
        tags=tag_list,
        sort_by=sort,
        sort_desc=True,
        limit=limit,
        offset=offset
    )


@router.get(
    "/tags",
    response_model=List[str],
    summary="Get all tags"
)
async def get_tags(
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> List[str]:
    """Get all unique tags across workspace prompts."""
    return await prompt_service.get_all_tags(db, workspace_id)


@router.get(
    "/{prompt_id}",
    response_model=PromptResponse,
    summary="Get prompt by ID"
)
async def get_prompt(
    prompt_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Get a specific prompt by ID."""
    prompt = await prompt_service.get_prompt(db, prompt_id, workspace_id)

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )

    return prompt


@router.patch(
    "/{prompt_id}",
    response_model=PromptResponse,
    summary="Update prompt"
)
async def update_prompt(
    prompt_id: UUID,
    prompt_update: PromptUpdate,
    workspace_id: UUID = Depends(get_current_workspace),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Update a prompt (creates version history)."""
    prompt = await prompt_service.update_prompt(
        db, prompt_id, workspace_id, user_id, prompt_update
    )

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )

    return prompt


@router.delete(
    "/{prompt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete prompt"
)
async def delete_prompt(
    prompt_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> None:
    """Soft-delete a prompt."""
    success = await prompt_service.delete_prompt(db, prompt_id, workspace_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )


@router.post(
    "/{prompt_id}/duplicate",
    response_model=PromptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate prompt"
)
async def duplicate_prompt(
    prompt_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Create a copy of an existing prompt."""
    prompt = await prompt_service.duplicate_prompt(db, prompt_id, workspace_id, user_id)

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )

    return prompt


@router.get(
    "/{prompt_id}/versions",
    response_model=List[PromptVersionResponse],
    summary="Get version history"
)
async def get_prompt_versions(
    prompt_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> List[PromptVersionResponse]:
    """Get version history for a prompt."""
    versions = await version_service.get_versions(db, prompt_id)
    return [PromptVersionResponse.model_validate(v) for v in versions]


@router.get(
    "/{prompt_id}/versions/{version}",
    response_model=PromptVersionResponse,
    summary="Get specific version"
)
async def get_prompt_version(
    prompt_id: UUID,
    version: int,
    db: AsyncSession = Depends(get_db)
) -> PromptVersionResponse:
    """Get a specific version of a prompt."""
    prompt_version = await version_service.get_version(db, prompt_id, version)

    if not prompt_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found"
        )

    return PromptVersionResponse.model_validate(prompt_version)
```

---

## Frontend Components

### Component Architecture

```
frontend/
├── app/
│   ├── (dashboard)/
│   │   └── prompts/
│   │       ├── page.tsx           (List view)
│   │       ├── [id]/
│   │       │   └── page.tsx       (Detail view)
│   │       └── components/
│   │           ├── PromptList.tsx
│   │           ├── PromptCard.tsx
│   │           ├── PromptEditor.tsx
│   │           ├── PromptDetail.tsx
│   │           ├── SearchBar.tsx
│   │           ├── TagFilter.tsx
│   │           └── VersionHistory.tsx
│   └── layout.tsx
├── components/
│   └── ui/                        (Shadcn components)
├── lib/
│   ├── api/
│   │   └── prompts.ts            (API client)
│   ├── hooks/
│   │   └── use-prompts.ts        (React Query hooks)
│   └── utils/
│       └── variable-highlight.ts  (Syntax highlighting)
```

### Key Components (TypeScript Interfaces)

**1. API Client (`lib/api/prompts.ts`)**

```typescript
/**
 * Prompt API client using fetch wrapper.
 */

import { apiClient } from './client';

export interface Prompt {
  id: string;
  workspace_id: string;
  user_id: string;
  name: string;
  description?: string;
  content: string;
  tags: string[];
  model_provider: 'openai' | 'anthropic' | 'google';
  model_name: string;
  variables: string[];
  version: number;
  created_at: string;
  updated_at: string;
}

export interface PromptListResponse {
  prompts: Prompt[];
  total: number;
  limit: number;
  offset: number;
}

export interface CreatePromptRequest {
  name: string;
  description?: string;
  content: string;
  tags?: string[];
  model_provider: string;
  model_name: string;
}

export interface UpdatePromptRequest {
  name?: string;
  description?: string;
  content?: string;
  tags?: string[];
  model_provider?: string;
  model_name?: string;
}

export interface PromptQueryParams {
  search?: string;
  tags?: string;
  sort?: string;
  limit?: number;
  offset?: number;
}

export const promptsApi = {
  list: (params?: PromptQueryParams) =>
    apiClient.get<PromptListResponse>('/prompts', { params }),

  get: (id: string) =>
    apiClient.get<Prompt>(`/prompts/${id}`),

  create: (data: CreatePromptRequest) =>
    apiClient.post<Prompt>('/prompts', data),

  update: (id: string, data: UpdatePromptRequest) =>
    apiClient.patch<Prompt>(`/prompts/${id}`, data),

  delete: (id: string) =>
    apiClient.delete(`/prompts/${id}`),

  duplicate: (id: string) =>
    apiClient.post<Prompt>(`/prompts/${id}/duplicate`),

  getTags: () =>
    apiClient.get<string[]>('/prompts/tags'),
};
```

**2. React Query Hooks (`lib/hooks/use-prompts.ts`)**

```typescript
/**
 * React Query hooks for prompt management.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { promptsApi, type Prompt, type CreatePromptRequest, type UpdatePromptRequest, type PromptQueryParams } from '@/lib/api/prompts';
import { toast } from 'sonner';

export const QUERY_KEYS = {
  prompts: (params?: PromptQueryParams) => ['prompts', params] as const,
  prompt: (id: string) => ['prompts', id] as const,
  tags: () => ['prompts', 'tags'] as const,
};

export function usePrompts(params?: PromptQueryParams) {
  return useQuery({
    queryKey: QUERY_KEYS.prompts(params),
    queryFn: () => promptsApi.list(params),
  });
}

export function usePrompt(id: string) {
  return useQuery({
    queryKey: QUERY_KEYS.prompt(id),
    queryFn: () => promptsApi.get(id),
    enabled: !!id,
  });
}

export function useCreatePrompt() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreatePromptRequest) => promptsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['prompts'] });
      toast.success('Prompt created successfully');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to create prompt');
    },
  });
}

export function useUpdatePrompt() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdatePromptRequest }) =>
      promptsApi.update(id, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['prompts'] });
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.prompt(variables.id) });
      toast.success('Prompt updated successfully');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to update prompt');
    },
  });
}

export function useDeletePrompt() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => promptsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['prompts'] });
      toast.success('Prompt deleted');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to delete prompt');
    },
  });
}

export function useDuplicatePrompt() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => promptsApi.duplicate(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['prompts'] });
      toast.success('Prompt duplicated');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to duplicate prompt');
    },
  });
}

export function useTags() {
  return useQuery({
    queryKey: QUERY_KEYS.tags(),
    queryFn: () => promptsApi.getTags(),
  });
}
```

**3. Variable Highlighting Utility (`lib/utils/variable-highlight.ts`)**

```typescript
/**
 * Utility for highlighting variables in prompt content.
 */

export const VARIABLE_REGEX = /\{\{([a-zA-Z0-9_-]+)\}\}/g;

export function extractVariables(content: string): string[] {
  const matches = content.match(VARIABLE_REGEX);
  if (!matches) return [];

  const variables = matches.map(match =>
    match.replace(/\{\{|\}\}/g, '')
  );

  // Remove duplicates and sort
  return Array.from(new Set(variables)).sort();
}

export function highlightVariables(content: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;

  content.replace(VARIABLE_REGEX, (match, varName, offset) => {
    // Add text before variable
    if (offset > lastIndex) {
      parts.push(content.substring(lastIndex, offset));
    }

    // Add highlighted variable
    parts.push(
      <span key={offset} className="text-blue-600 bg-blue-50 px-1 rounded">
        {match}
      </span>
    );

    lastIndex = offset + match.length;
    return match;
  });

  // Add remaining text
  if (lastIndex < content.length) {
    parts.push(content.substring(lastIndex));
  }

  return parts;
}
```

---

## Error Handling

### Error Response Format

All API errors follow a consistent format:

```json
{
  "detail": "Error message here"
}
```

### HTTP Status Codes

| Status | Meaning | Usage |
|--------|---------|-------|
| 200 | OK | Successful GET, PATCH |
| 201 | Created | Successful POST (create) |
| 204 | No Content | Successful DELETE |
| 400 | Bad Request | Validation error, malformed request |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | User lacks permission for resource |
| 404 | Not Found | Resource doesn't exist |
| 422 | Unprocessable Entity | Pydantic validation error |
| 500 | Internal Server Error | Unexpected server error |

### Frontend Error Handling

```typescript
// Example error handling in React Query
const { data, error, isError } = usePrompts();

if (isError) {
  const message = error.response?.data?.detail || 'An error occurred';
  toast.error(message);
}
```

---

## Testing Strategy

### Backend Testing

**Unit Tests (`tests/services/test_variable_service.py`):**

```python
import pytest
from app.services.variable_service import variable_service


class TestVariableDetection:
    def test_extract_single_variable(self):
        content = "Hello {{name}}"
        variables = variable_service.extract_variables(content)
        assert variables == ["name"]

    def test_extract_multiple_variables(self):
        content = "Write about {{topic}} in {{tone}} tone"
        variables = variable_service.extract_variables(content)
        assert variables == ["tone", "topic"]  # Sorted

    def test_extract_duplicate_variables(self):
        content = "{{name}} said hi to {{name}}"
        variables = variable_service.extract_variables(content)
        assert variables == ["name"]  # No duplicates

    def test_no_variables(self):
        content = "This is plain text"
        variables = variable_service.extract_variables(content)
        assert variables == []

    def test_invalid_syntax_ignored(self):
        content = "{variable} {{}} {{invalid!}} {{valid_var}}"
        variables = variable_service.extract_variables(content)
        assert variables == ["valid_var"]
```

**Integration Tests (`tests/api/test_prompts.py`):**

```python
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_prompt(client: AsyncClient, auth_headers):
    response = await client.post(
        "/api/v1/prompts",
        headers=auth_headers,
        json={
            "name": "Test Prompt",
            "content": "Hello {{name}}",
            "model_provider": "openai",
            "model_name": "gpt-4o",
            "tags": ["test"]
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Prompt"
    assert data["variables"] == ["name"]
    assert data["version"] == 1


@pytest.mark.asyncio
async def test_update_prompt_creates_version(client: AsyncClient, auth_headers):
    # Create prompt
    create_response = await client.post(
        "/api/v1/prompts",
        headers=auth_headers,
        json={
            "name": "Original",
            "content": "Content",
            "model_provider": "openai",
            "model_name": "gpt-4o"
        }
    )
    prompt_id = create_response.json()["id"]

    # Update prompt
    update_response = await client.patch(
        f"/api/v1/prompts/{prompt_id}",
        headers=auth_headers,
        json={"name": "Updated"}
    )

    assert update_response.status_code == 200
    assert update_response.json()["version"] == 2

    # Check version history
    versions_response = await client.get(
        f"/api/v1/prompts/{prompt_id}/versions",
        headers=auth_headers
    )

    versions = versions_response.json()
    assert len(versions) == 1
    assert versions[0]["name"] == "Original"
```

### Frontend Testing

**Component Tests (using React Testing Library):**

```typescript
import { render, screen, fireEvent } from '@testing-library/react';
import { PromptCard } from './PromptCard';

describe('PromptCard', () => {
  const mockPrompt = {
    id: '123',
    name: 'Test Prompt',
    description: 'Test description',
    content: 'Content with {{variable}}',
    tags: ['test', 'demo'],
    model_provider: 'openai',
    model_name: 'gpt-4o',
    variables: ['variable'],
    version: 1,
    created_at: '2025-10-15T10:00:00Z',
    updated_at: '2025-10-15T10:00:00Z',
  };

  it('renders prompt name and description', () => {
    render(<PromptCard prompt={mockPrompt} />);

    expect(screen.getByText('Test Prompt')).toBeInTheDocument();
    expect(screen.getByText('Test description')).toBeInTheDocument();
  });

  it('displays tags', () => {
    render(<PromptCard prompt={mockPrompt} />);

    expect(screen.getByText('test')).toBeInTheDocument();
    expect(screen.getByText('demo')).toBeInTheDocument();
  });

  it('shows model provider', () => {
    render(<PromptCard prompt={mockPrompt} />);

    expect(screen.getByText(/gpt-4o/i)).toBeInTheDocument();
  });
});
```

---

**Document Status:** Ready for Review
**Next Step:** Tasks document creation (after approval)
**Owner:** Development Team
