# Technical Architecture Document - Local MVP
# Prompt Workbench

**Version:** 1.0 - Local Development  
**Last Updated:** October 15, 2025  
**Status:** MVP Development Guide

---

## Table of Contents

1. [Local Development Stack](#local-development-stack)
2. [Project Structure](#project-structure)
3. [Database Setup](#database-setup)
4. [Backend Setup (FastAPI)](#backend-setup-fastapi)
5. [Frontend Setup (Next.js)](#frontend-setup-nextjs)
6. [Development Workflow](#development-workflow)
7. [Environment Configuration](#environment-configuration)
8. [Testing & Debugging](#testing--debugging)

---

## Local Development Stack

### Simplified Architecture

```
┌─────────────────────────────────────────┐
│           YOUR COMPUTER                  │
├─────────────────────────────────────────┤
│                                          │
│  ┌────────────────┐  ┌────────────────┐ │
│  │   Next.js      │  │   FastAPI      │ │
│  │  localhost:3000│  │ localhost:8000 │ │
│  └────────────────┘  └────────────────┘ │
│          │                   │           │
│          └─────────┬─────────┘           │
│                    ↓                     │
│          ┌─────────────────┐             │
│          │    SUPABASE     │             │
│          │   (Cloud/Free)  │             │
│          │  - PostgreSQL   │             │
│          │  - Auth         │             │
│          │  - Storage      │             │
│          └─────────────────┘             │
│                                          │
└─────────────────────────────────────────┘
```

### Technology Stack (Unchanged)

| Category | Technology | Why |
|----------|-----------|-----|
| **Frontend** | Next.js 14 + React 18 | SSR, great DX, fast iteration |
| **Backend** | FastAPI + Python 3.12 | Modern, async, auto docs |
| **Database** | Supabase PostgreSQL | Hosted Postgres, auth built-in, free tier |
| **Cache/Queue** | Redis 7 (optional) | Sessions, rate limiting (can skip for MVP) |
| **Auth** | Supabase Auth | Built-in, secure, social logins ready |
| **Styling** | TailwindCSS + Shadcn/ui | Rapid development |
| **State** | Zustand + React Query | Simple, performant |

### What's Different from Production

| Feature | Production | Local MVP |
|---------|-----------|-----------|
| **Hosting** | AWS ECS + Vercel | localhost:3000, localhost:8000 |
| **Database** | Supabase PostgreSQL | Same - Supabase free tier |
| **Auth** | Supabase Auth | Same - Supabase Auth |
| **Redis** | Upstash | Skip for MVP (optional) |
| **File Storage** | S3 + CloudFront | Local file system (or Supabase Storage) |
| **Load Balancer** | AWS ALB | Not needed |
| **Monitoring** | Sentry + Axiom | Console logs |
| **CI/CD** | GitHub Actions | Not needed |

---

## Project Structure

```
prompt-workbench/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app entry point
│   │   ├── config.py               # Settings
│   │   ├── database.py             # DB connection
│   │   ├── models/                 # Pydantic models (API schemas)
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── prompt.py
│   │   │   ├── flow.py
│   │   │   ├── run.py
│   │   │   └── snippet.py
│   │   ├── schemas/                # SQLAlchemy ORM models
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── prompt.py
│   │   │   ├── flow.py
│   │   │   ├── run.py
│   │   │   └── snippet.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py             # Login, register, JWT
│   │   │   ├── prompts.py          # Prompt CRUD
│   │   │   ├── flows.py            # Flow CRUD
│   │   │   ├── runs.py             # Execution endpoints
│   │   │   └── snippets.py         # Snippet CRUD
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── llm_service.py      # LLM provider integrations
│   │   │   ├── template_service.py # Variable/snippet injection
│   │   │   └── auth_service.py     # JWT creation/validation
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── security.py         # Password hashing, encryption
│   ├── alembic/                    # Database migrations
│   │   ├── versions/
│   │   └── env.py
│   ├── tests/
│   │   └── test_api/
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
├── frontend/
│   ├── app/
│   │   ├── (auth)/
│   │   │   ├── login/
│   │   │   │   └── page.tsx
│   │   │   └── register/
│   │   │       └── page.tsx
│   │   ├── (dashboard)/
│   │   │   ├── prompts/
│   │   │   │   ├── page.tsx
│   │   │   │   ├── new/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── [id]/
│   │   │   │       ├── page.tsx
│   │   │   │       └── run/
│   │   │   │           └── page.tsx
│   │   │   ├── flows/
│   │   │   │   └── ... (similar structure)
│   │   │   ├── snippets/
│   │   │   │   └── page.tsx
│   │   │   ├── runs/
│   │   │   │   └── page.tsx
│   │   │   └── layout.tsx
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── components/
│   │   ├── ui/                     # Shadcn components
│   │   ├── prompts/
│   │   │   ├── prompt-editor.tsx
│   │   │   ├── prompt-list.tsx
│   │   │   └── variable-form.tsx
│   │   ├── flows/
│   │   │   └── canvas.tsx
│   │   └── layout/
│   │       └── sidebar.tsx
│   ├── lib/
│   │   ├── api/
│   │   │   └── client.ts           # Axios config
│   │   ├── hooks/
│   │   │   ├── use-auth.ts
│   │   │   └── use-prompts.ts
│   │   └── stores/
│   │       └── auth-store.ts
│   ├── public/
│   ├── package.json
│   ├── .env.local.example
│   └── .env.local
├── docker-compose.yml              # PostgreSQL + Redis
├── README.md
└── .gitignore
```

---

## Database Setup

### Supabase Setup (5 minutes)

**Step 1: Create Supabase Project**

1. Go to [supabase.com](https://supabase.com)
2. Sign up / Log in (free account)
3. Click "New Project"
4. Fill in:
   - **Name:** `prompt-workbench-dev`
   - **Database Password:** Generate a strong password (save it!)
   - **Region:** Choose closest to you
   - **Pricing Plan:** Free
5. Click "Create new project"
6. Wait ~2 minutes for provisioning

**Step 2: Get Connection Details**

1. In your project dashboard, go to **Settings** → **Database**
2. Copy these values (you'll need them):
   - **Connection string** (URI format)
   - **URL:** `postgresql://postgres:[password]@[host]:5432/postgres`

3. Go to **Settings** → **API**
4. Copy these values:
   - **Project URL:** `https://xxxxx.supabase.co`
   - **anon public key:** `eyJhbGc...`
   - **service_role key:** `eyJhbGc...` (keep this secret!)

**Step 3: Apply Database Schema**

You can apply the schema in two ways:

**Option A: Using Supabase SQL Editor (Easiest)**

1. In Supabase Dashboard, go to **SQL Editor**
2. Click "New query"
3. Paste this SQL:

```sql
-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Note: Supabase already has auth.users table for authentication
-- We'll create a profiles table to extend user data

-- User profiles (extends Supabase auth.users)
CREATE TABLE profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Workspaces (for MVP, each user has one personal workspace)
CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- API Keys (encrypted)
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    provider TEXT NOT NULL CHECK (provider IN ('openai', 'anthropic', 'google')),
    encrypted_key TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(workspace_id, provider)
);

-- Prompts
CREATE TABLE prompts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    content TEXT NOT NULL,
    variables JSONB DEFAULT '[]',
    tags TEXT[] DEFAULT '{}',
    model_provider TEXT,
    model_name TEXT,
    version INTEGER DEFAULT 1,
    parent_id UUID REFERENCES prompts(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Snippets
CREATE TABLE snippets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(workspace_id, name)
);

-- Flows
CREATE TABLE flows (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    nodes JSONB NOT NULL,
    edges JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Runs (execution history)
CREATE TABLE runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    prompt_id UUID REFERENCES prompts(id) ON DELETE SET NULL,
    flow_id UUID REFERENCES flows(id) ON DELETE SET NULL,
    inputs JSONB NOT NULL,
    outputs JSONB,
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    error_message TEXT,
    tokens_used INTEGER,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    CHECK (prompt_id IS NOT NULL OR flow_id IS NOT NULL)
);

-- Indexes for performance
CREATE INDEX idx_prompts_workspace ON prompts(workspace_id);
CREATE INDEX idx_prompts_tags ON prompts USING GIN(tags);
CREATE INDEX idx_prompts_search ON prompts USING GIN(to_tsvector('english', name || ' ' || COALESCE(content, '')));
CREATE INDEX idx_runs_workspace ON runs(workspace_id);
CREATE INDEX idx_runs_created ON runs(started_at DESC);

-- Enable Row Level Security (RLS)
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE prompts ENABLE ROW LEVEL SECURITY;
ALTER TABLE snippets ENABLE ROW LEVEL SECURITY;
ALTER TABLE flows ENABLE ROW LEVEL SECURITY;
ALTER TABLE runs ENABLE ROW LEVEL SECURITY;

-- RLS Policies: Users can only access their own workspace data
CREATE POLICY "Users can view own profile"
  ON profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "Users can view own workspaces"
  ON workspaces FOR ALL
  USING (auth.uid() = user_id);

CREATE POLICY "Users can manage workspace prompts"
  ON prompts FOR ALL
  USING (workspace_id IN (SELECT id FROM workspaces WHERE user_id = auth.uid()));

CREATE POLICY "Users can manage workspace snippets"
  ON snippets FOR ALL
  USING (workspace_id IN (SELECT id FROM workspaces WHERE user_id = auth.uid()));

CREATE POLICY "Users can manage workspace flows"
  ON flows FOR ALL
  USING (workspace_id IN (SELECT id FROM workspaces WHERE user_id = auth.uid()));

CREATE POLICY "Users can manage workspace runs"
  ON runs FOR ALL
  USING (workspace_id IN (SELECT id FROM workspaces WHERE user_id = auth.uid()));

CREATE POLICY "Users can manage workspace api_keys"
  ON api_keys FOR ALL
  USING (workspace_id IN (SELECT id FROM workspaces WHERE user_id = auth.uid()));

-- Function to create profile and workspace on signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  -- Create profile
  INSERT INTO public.profiles (id, email)
  VALUES (new.id, new.email);
  
  -- Create default workspace
  INSERT INTO public.workspaces (name, user_id)
  VALUES (new.email || '''s Workspace', new.id);
  
  RETURN new;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Trigger to automatically create profile + workspace on signup
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE PROCEDURE public.handle_new_user();
```

4. Click "Run" (or press Cmd/Ctrl + Enter)
5. You should see "Success. No rows returned"

**Option B: Using psql CLI**

```bash
# Save the SQL above to a file: init.sql
# Then run:
psql "postgresql://postgres:[YOUR_PASSWORD]@[YOUR_HOST]:5432/postgres" -f init.sql
```

**Step 4: Verify Setup**

1. In Supabase Dashboard, go to **Table Editor**
2. You should see tables: `profiles`, `workspaces`, `prompts`, `snippets`, `flows`, `runs`, `api_keys`

✅ Database setup complete!

---

## Backend Setup (FastAPI)

### Initial Setup

```bash
cd backend

# Create virtual environment
python3.12 -m venv venv

# Activate (macOS/Linux)
source venv/bin/activate

# Activate (Windows)
# venv\Scripts\activate

# Install dependencies
pip install fastapi uvicorn sqlalchemy asyncpg alembic pydantic pydantic-settings \
    supabase httpx \
    openai anthropic google-generativeai python-dotenv
```

### requirements.txt

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy==2.0.25
asyncpg==0.29.0
alembic==1.13.1
pydantic==2.5.3
pydantic-settings==2.1.0
supabase==2.3.4
httpx==0.26.0
openai==1.10.0
anthropic==0.21.3
google-generativeai==0.3.2
python-dotenv==1.0.0
```

### Configuration (backend/app/config.py)

```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # App
    APP_NAME: str = "Prompt Workbench"
    DEBUG: bool = True
    
    # Supabase
    SUPABASE_URL: str  # https://xxxxx.supabase.co
    SUPABASE_KEY: str  # anon public key
    SUPABASE_SERVICE_KEY: str  # service_role key (for admin operations)
    
    # Database (direct connection for SQLAlchemy)
    DATABASE_URL: str  # postgresql://postgres:[password]@[host]:5432/postgres
    
    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    class Config:
        env_file = ".env"

@lru_cache
def get_settings():
    return Settings()
```

### Database Connection (backend/app/database.py)

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import get_settings

settings = get_settings()

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # Log SQL queries
    future=True,
)

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Base class for ORM models
Base = declarative_base()

# Dependency for FastAPI
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

### Main App (backend/app/main.py)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.api import auth, prompts, flows, runs, snippets

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(prompts.router, prefix="/api/prompts", tags=["prompts"])
app.include_router(flows.router, prefix="/api/flows", tags=["flows"])
app.include_router(runs.router, prefix="/api/runs", tags=["runs"])
app.include_router(snippets.router, prefix="/api/snippets", tags=["snippets"])

@app.get("/")
async def root():
    return {"message": "Prompt Workbench API"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
```

### Authentication with Supabase (backend/app/services/auth_service.py)

```python
from supabase import create_client, Client
from app.config import get_settings

settings = get_settings()

# Initialize Supabase client
supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)

def verify_supabase_token(token: str) -> dict:
    """Verify Supabase JWT token and return user info."""
    try:
        user = supabase.auth.get_user(token)
        return {
            "user_id": user.user.id,
            "email": user.user.email,
        }
    except Exception as e:
        raise ValueError(f"Invalid token: {str(e)}")
```

### Auth Router with Supabase (backend/app/api/auth.py)

```python
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from uuid import UUID

from app.database import get_db
from app.schemas.user import Workspace
from app.services.auth_service import verify_supabase_token, supabase

router = APIRouter()
security = HTTPBearer()

# Pydantic models
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: str
    email: str
    workspace_id: UUID

# Register
@router.post("/register", response_model=TokenResponse)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    try:
        # Create user in Supabase Auth
        response = supabase.auth.sign_up({
            "email": request.email,
            "password": request.password,
        })
        
        if not response.user:
            raise HTTPException(status_code=400, detail="Registration failed")
        
        # Note: The database trigger will automatically create profile and workspace
        
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Login
@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    try:
        # Sign in with Supabase
        response = supabase.auth.sign_in_with_password({
            "email": request.email,
            "password": request.password,
        })
        
        if not response.session:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
        }
    
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid credentials")

# Logout
@router.post("/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        supabase.auth.sign_out()
        return {"message": "Logged out successfully"}
    except Exception:
        pass  # Silent fail is fine for logout

# Get current user (dependency for other routes)
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    try:
        # Verify token with Supabase
        user_info = verify_supabase_token(credentials.credentials)
        user_id = user_info["user_id"]
        
        # Get user's workspace
        result = await db.execute(
            select(Workspace).where(Workspace.user_id == user_id)
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        return {
            "user_id": user_id,
            "email": user_info["email"],
            "workspace_id": str(workspace.id)
        }
    
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")

# Get current user info
@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["user_id"],
        "email": current_user["email"],
        "workspace_id": current_user["workspace_id"]
    }
```

### ORM Models (backend/app/schemas/user.py)

```python
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from app.database import Base

# Note: We don't create a users table here because Supabase manages auth.users
# We only reference it via foreign keys

class Workspace(Base):
    __tablename__ = "workspaces"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)  # References auth.users(id)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

### Prompts Router (backend/app/api/prompts.py)

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from uuid import UUID
from pydantic import BaseModel

from app.database import get_db
from app.schemas.prompt import Prompt as PromptModel
from app.api.auth import get_current_user

router = APIRouter()

# Pydantic models
class VariableDefinition(BaseModel):
    name: str
    type: str = "text"
    required: bool = True
    default: str | None = None

class PromptCreate(BaseModel):
    name: str
    description: str | None = None
    content: str
    variables: List[VariableDefinition] = []
    tags: List[str] = []
    model_provider: str | None = None
    model_name: str | None = None

class PromptResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    content: str
    variables: List[dict]
    tags: List[str]
    model_provider: str | None
    model_name: str | None
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True

# Create prompt
@router.post("/", response_model=PromptResponse, status_code=201)
async def create_prompt(
    prompt: PromptCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    new_prompt = PromptModel(
        workspace_id=current_user["workspace_id"],
        name=prompt.name,
        description=prompt.description,
        content=prompt.content,
        variables=[v.model_dump() for v in prompt.variables],
        tags=prompt.tags,
        model_provider=prompt.model_provider,
        model_name=prompt.model_name,
    )
    db.add(new_prompt)
    await db.commit()
    await db.refresh(new_prompt)
    return new_prompt

# List prompts
@router.get("/", response_model=List[PromptResponse])
async def list_prompts(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(PromptModel)
        .where(PromptModel.workspace_id == current_user["workspace_id"])
        .order_by(PromptModel.created_at.desc())
    )
    return result.scalars().all()

# Get single prompt
@router.get("/{prompt_id}", response_model=PromptResponse)
async def get_prompt(
    prompt_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(PromptModel).where(
            PromptModel.id == prompt_id,
            PromptModel.workspace_id == current_user["workspace_id"]
        )
    )
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return prompt

# Update prompt
@router.patch("/{prompt_id}", response_model=PromptResponse)
async def update_prompt(
    prompt_id: UUID,
    updates: PromptCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(PromptModel).where(
            PromptModel.id == prompt_id,
            PromptModel.workspace_id == current_user["workspace_id"]
        )
    )
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Update fields
    prompt.name = updates.name
    prompt.description = updates.description
    prompt.content = updates.content
    prompt.variables = [v.model_dump() for v in updates.variables]
    prompt.tags = updates.tags
    prompt.model_provider = updates.model_provider
    prompt.model_name = updates.model_name
    
    await db.commit()
    await db.refresh(prompt)
    return prompt

# Delete prompt
@router.delete("/{prompt_id}", status_code=204)
async def delete_prompt(
    prompt_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(PromptModel).where(
            PromptModel.id == prompt_id,
            PromptModel.workspace_id == current_user["workspace_id"]
        )
    )
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    await db.delete(prompt)
    await db.commit()
```

### ORM Model for Prompts (backend/app/schemas/prompt.py)

```python
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Integer, ARRAY
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from app.database import Base

class Prompt(Base):
    __tablename__ = "prompts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"))
    name = Column(String, nullable=False)
    description = Column(Text)
    content = Column(Text, nullable=False)
    variables = Column(JSONB, default=[])
    tags = Column(ARRAY(String), default=[])
    model_provider = Column(String)
    model_name = Column(String)
    version = Column(Integer, default=1)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("prompts.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

### LLM Service (backend/app/services/llm_service.py)

```python
from typing import AsyncGenerator
import openai
import anthropic
import google.generativeai as genai

class LLMService:
    @staticmethod
    async def generate_stream(
        provider: str,
        model: str,
        api_key: str,
        prompt: str
    ) -> AsyncGenerator[str, None]:
        """Stream generated text from LLM provider."""
        
        if provider == "openai":
            client = openai.AsyncOpenAI(api_key=api_key)
            stream = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                stream=True
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        
        elif provider == "anthropic":
            client = anthropic.AsyncAnthropic(api_key=api_key)
            async with client.messages.stream(
                model=model,
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}]
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        
        elif provider == "google":
            genai.configure(api_key=api_key)
            model_client = genai.GenerativeModel(model)
            response = await model_client.generate_content_async(prompt, stream=True)
            async for chunk in response:
                yield chunk.text
        
        else:
            raise ValueError(f"Unknown provider: {provider}")
```

### Run Endpoint (backend/app/api/runs.py) - Basic Version

```python
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from uuid import UUID
import json

from app.database import get_db
from app.schemas.prompt import Prompt
from app.schemas.api_key import APIKey
from app.services.llm_service import LLMService
from app.api.auth import get_current_user
from app.utils.security import decrypt_api_key

router = APIRouter()

class RunRequest(BaseModel):
    inputs: dict

@router.post("/prompts/{prompt_id}/run")
async def run_prompt(
    prompt_id: UUID,
    run_request: RunRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Get prompt
    result = await db.execute(
        select(Prompt).where(
            Prompt.id == prompt_id,
            Prompt.workspace_id == current_user["workspace_id"]
        )
    )
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Get API key for provider
    result = await db.execute(
        select(APIKey).where(
            APIKey.workspace_id == current_user["workspace_id"],
            APIKey.provider == prompt.model_provider
        )
    )
    api_key_record = result.scalar_one_or_none()
    if not api_key_record:
        raise HTTPException(status_code=400, detail=f"No API key configured for {prompt.model_provider}")
    
    # Decrypt API key
    api_key = decrypt_api_key(api_key_record.encrypted_key)
    
    # Inject variables
    final_prompt = prompt.content
    for var_name, var_value in run_request.inputs.items():
        final_prompt = final_prompt.replace(f"{{{{{var_name}}}}}", str(var_value))
    
    # Stream response
    async def stream_generator():
        try:
            yield 'data: {"type":"start"}\n\n'
            
            async for chunk in LLMService.generate_stream(
                prompt.model_provider,
                prompt.model_name,
                api_key,
                final_prompt
            ):
                yield f'data: {json.dumps({"type":"chunk","content":chunk})}\n\n'
            
            yield 'data: {"type":"done"}\n\n'
        except Exception as e:
            yield f'data: {json.dumps({"type":"error","message":str(e)})}\n\n'
    
    return StreamingResponse(stream_generator(), media_type="text/event-stream")
```

### Environment File (backend/.env)

```bash
# Supabase
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=your-anon-public-key
SUPABASE_SERVICE_KEY=your-service-role-key

# Database (get from Supabase Settings -> Database)
# Format: postgresql://postgres:[password]@[host]:5432/postgres
DATABASE_URL=postgresql+asyncpg://postgres:[YOUR_PASSWORD]@db.[PROJECT_REF].supabase.co:5432/postgres

# CORS
CORS_ORIGINS=["http://localhost:3000"]

# App
DEBUG=true
```

**How to get these values:**

1. **SUPABASE_URL**: Go to Supabase Dashboard → Settings → API → Project URL
2. **SUPABASE_KEY**: Go to Supabase Dashboard → Settings → API → anon public key
3. **SUPABASE_SERVICE_KEY**: Go to Supabase Dashboard → Settings → API → service_role key
4. **DATABASE_URL**: Go to Supabase Dashboard → Settings → Database → Connection string (URI format)
   - Click "Display connection pooler" toggle OFF to get direct connection
   - Replace `[YOUR-PASSWORD]` with your database password
   - Add `postgresql+asyncpg://` at the start (replacing `postgresql://`)

### Run Backend

```bash
cd backend

# Activate venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Run with hot reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or
python -m app.main
```

**API will be available at:** `http://localhost:8000`  
**API docs:** `http://localhost:8000/docs`

---

## Frontend Setup (Next.js)

### Initial Setup

```bash
cd frontend

# Create Next.js app
npx create-next-app@latest . --typescript --tailwind --app --no-src-dir

# Install dependencies
npm install @tanstack/react-query axios zustand
npm install @supabase/supabase-js @supabase/ssr
npm install @radix-ui/react-dialog @radix-ui/react-dropdown-menu @radix-ui/react-label
npm install class-variance-authority clsx tailwind-merge
npm install lucide-react
npm install reactflow

# Install Shadcn/ui
npx shadcn-ui@latest init

# Add Shadcn components
npx shadcn-ui@latest add button input label textarea dialog dropdown-menu
```

### Supabase Client (frontend/lib/supabase/client.ts)

```typescript
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!

export const supabase = createClient(supabaseUrl, supabaseAnonKey)
```

### API Client (frontend/lib/api/client.ts)

```typescript
import axios from 'axios'
import { supabase } from '@/lib/supabase/client'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add Supabase auth token to requests
apiClient.interceptors.request.use(async (config) => {
  const { data: { session } } = await supabase.auth.getSession()
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`
  }
  return config
})

// Handle 401 errors
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      await supabase.auth.signOut()
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Prompts API
export const promptsApi = {
  list: () => apiClient.get('/api/prompts'),
  get: (id: string) => apiClient.get(`/api/prompts/${id}`),
  create: (data: any) => apiClient.post('/api/prompts', data),
  update: (id: string, data: any) => apiClient.patch(`/api/prompts/${id}`, data),
  delete: (id: string) => apiClient.delete(`/api/prompts/${id}`),
  run: (id: string, inputs: any) => 
    apiClient.post(`/api/runs/prompts/${id}/run`, { inputs }),
}
```

### Auth Store (frontend/lib/stores/auth-store.ts)

```typescript
import { create } from 'zustand'
import { User } from '@supabase/supabase-js'

interface AuthState {
  user: User | null
  setUser: (user: User | null) => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  setUser: (user) => set({ user }),
}))
```

### Login Page (frontend/app/(auth)/login/page.tsx)

```typescript
'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { supabase } from '@/lib/supabase/client'
import { useAuthStore } from '@/lib/stores/auth-store'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

export default function LoginPage() {
  const router = useRouter()
  const { setUser } = useAuthStore()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
      })

      if (error) throw error

      setUser(data.user)
      router.push('/prompts')
    } catch (err: any) {
      setError(err.message || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="w-full max-w-md space-y-8 p-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold">Prompt Workbench</h1>
          <p className="mt-2 text-gray-600">Sign in to your account</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {error && (
            <div className="rounded-md bg-red-50 p-4 text-sm text-red-800">
              {error}
            </div>
          )}

          <div>
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div>
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </Button>
        </form>

        <p className="text-center text-sm text-gray-600">
          Don't have an account?{' '}
          <a href="/register" className="text-blue-600 hover:underline">
            Register
          </a>
        </p>
      </div>
    </div>
  )
}
```

### Register Page (frontend/app/(auth)/register/page.tsx)

```typescript
'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { supabase } from '@/lib/supabase/client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

export default function RegisterPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
      })

      if (error) throw error

      // Check if email confirmation is required
      if (data.user && !data.session) {
        setError('Please check your email to confirm your account')
      } else {
        router.push('/prompts')
      }
    } catch (err: any) {
      setError(err.message || 'Registration failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="w-full max-w-md space-y-8 p-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold">Create Account</h1>
          <p className="mt-2 text-gray-600">Get started with Prompt Workbench</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {error && (
            <div className="rounded-md bg-red-50 p-4 text-sm text-red-800">
              {error}
            </div>
          )}

          <div>
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div>
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
            />
            <p className="mt-1 text-xs text-gray-500">
              Must be at least 6 characters
            </p>
          </div>

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? 'Creating account...' : 'Create Account'}
          </Button>
        </form>

        <p className="text-center text-sm text-gray-600">
          Already have an account?{' '}
          <a href="/login" className="text-blue-600 hover:underline">
            Sign in
          </a>
        </p>
      </div>
    </div>
  )
}
```

### Prompts List Page (frontend/app/(dashboard)/prompts/page.tsx)

```typescript
'use client'

import { useQuery } from '@tanstack/react-query'
import { promptsApi } from '@/lib/api/client'
import { Button } from '@/components/ui/button'
import { useRouter } from 'next/navigation'

export default function PromptsPage() {
  const router = useRouter()
  
  const { data: prompts, isLoading } = useQuery({
    queryKey: ['prompts'],
    queryFn: async () => {
      const response = await promptsApi.list()
      return response.data
    },
  })

  if (isLoading) return <div>Loading...</div>

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-3xl font-bold">My Prompts</h1>
        <Button onClick={() => router.push('/prompts/new')}>
          + New Prompt
        </Button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {prompts?.map((prompt: any) => (
          <div
            key={prompt.id}
            className="border rounded-lg p-4 hover:shadow-lg cursor-pointer"
            onClick={() => router.push(`/prompts/${prompt.id}`)}
          >
            <h3 className="font-semibold text-lg">{prompt.name}</h3>
            {prompt.description && (
              <p className="text-sm text-gray-600 mt-2">{prompt.description}</p>
            )}
            <div className="mt-4 flex items-center gap-2 text-xs text-gray-500">
              {prompt.model_provider && (
                <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded">
                  {prompt.model_provider}
                </span>
              )}
              {prompt.tags?.map((tag: string) => (
                <span key={tag} className="bg-gray-100 px-2 py-1 rounded">
                  {tag}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>

      {prompts?.length === 0 && (
        <div className="text-center py-12 text-gray-500">
          <p>No prompts yet. Create your first one!</p>
        </div>
      )}
    </div>
  )
}
```

### Environment File (frontend/.env.local)

```bash
# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8000

# Supabase
NEXT_PUBLIC_SUPABASE_URL=https://xxxxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-public-key
```

**Get these values from:**
- Supabase Dashboard → Settings → API → Project URL
- Supabase Dashboard → Settings → API → anon public key

### Run Frontend

```bash
cd frontend

npm run dev
```

**Frontend will be available at:** `http://localhost:3000`

---

## Development Workflow

### Daily Development Flow

```bash
# Terminal 1 - Start backend
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
uvicorn app.main:app --reload

# Terminal 2 - Start frontend
cd frontend
npm run dev

# Open browser
open http://localhost:3000
```

**Note:** No Docker needed! Database is hosted on Supabase.

### Making Database Changes

```bash
cd backend

# Create migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Project Commands

```bash
# Backend
cd backend
pip install -r requirements.txt    # Install deps
pytest                              # Run tests
black app/                          # Format code
mypy app/                          # Type check

# Frontend
cd frontend
npm install                        # Install deps
npm run build                      # Build for production
npm run lint                       # Lint code
npm run type-check                 # Type check
```

---

## Environment Configuration

### Backend Environment Variables

```bash
# backend/.env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/prompt_workbench
REDIS_URL=redis://localhost:6379
USE_REDIS=false
SECRET_KEY=generate-with-openssl-rand-hex-32
CORS_ORIGINS=["http://localhost:3000"]
DEBUG=true
```

### Frontend Environment Variables

```bash
# frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## Testing & Debugging

### Testing API with cURL

```bash
# Register (will use Supabase Auth in backend)
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# Response will include: access_token, refresh_token
# Save the access_token for next requests

# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# Get prompts (replace YOUR_ACCESS_TOKEN)
curl http://localhost:8000/api/prompts \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Create prompt
curl -X POST http://localhost:8000/api/prompts \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name":"Test Prompt",
    "content":"Hello {{name}}",
    "variables":[{"name":"name","type":"text"}]
  }'
```

### API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation (Swagger UI).

### Common Issues

**Issue:** "Invalid token" error  
**Solution:** Make sure you're using the access_token from login/register response

**Issue:** Backend can't connect to Supabase  
**Solution:** 
- Check DATABASE_URL in backend/.env
- Verify SUPABASE_URL and SUPABASE_KEY are correct
- Make sure your Supabase project is running (not paused)

**Issue:** Frontend authentication fails  
**Solution:** 
- Check NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in frontend/.env.local
- Open browser console to see detailed error messages

**Issue:** CORS errors  
**Solution:** Verify CORS_ORIGINS in backend/.env includes frontend URL

**Issue:** "Relation does not exist" database error  
**Solution:** 
- Make sure you ran the SQL schema in Supabase SQL Editor
- Check you're connected to the right Supabase project

---

## Next Steps

### Important: Disable Email Confirmation for Local Dev

By default, Supabase requires email confirmation. For local development, disable this:

1. Go to Supabase Dashboard → Authentication → Settings
2. Find "Email Confirmations" section
3. Toggle OFF "Enable email confirmations"
4. Save changes

Now users can register and login immediately without checking email!

### MVP Completion Checklist

**Week 1: Foundation**
- [x] Backend setup complete
- [x] Database schema created
- [x] Auth working (register/login)
- [x] Frontend scaffold

**Week 2: Prompts**
- [ ] Prompt CRUD endpoints
- [ ] Prompt editor component
- [ ] Variable detection ({{variable}})
- [ ] Prompt list/detail pages

**Week 3: Execution**
- [ ] LLM service integration
- [ ] API key management
- [ ] Run prompt endpoint (streaming)
- [ ] Run interface (frontend)

**Week 4: Polish**
- [ ] Snippet system
- [ ] Run history
- [ ] Error handling
- [ ] Testing

### MVP Features Priority

1. **Must Have (MVP Core)**
   - Auth (register/login)
   - Prompt CRUD
   - Variables {{name}}
   - Run against OpenAI/Anthropic/Google
   - Basic UI

2. **Should Have (MVP+)**
   - Snippets @role
   - Run history
   - Tags and search
   - Model selector

3. **Nice to Have (Post-MVP)**
   - Flows (Canvas)
   - Sharing
   - Teams
   - Version history

---

## Tips for Local Development

### Use ngrok for Mobile Testing

```bash
# Install ngrok
brew install ngrok  # macOS
# or download from ngrok.com

# Expose backend
ngrok http 8000

# Update frontend .env.local with ngrok URL
NEXT_PUBLIC_API_URL=https://abc123.ngrok.io
```

### Use Supabase Dashboard

**Database Management:**
- **Table Editor**: View and edit data directly
- **SQL Editor**: Run custom queries
- **Database**: View connection details, backups
- **Authentication**: View users, configure auth settings

**Useful views in Supabase:**
- See all users: Go to Authentication → Users
- Query database: Go to SQL Editor → New query
- View table data: Go to Table Editor → Select table

### Use API Client

**Recommended:**
- [Postman](https://www.postman.com/)
- [Insomnia](https://insomnia.rest/)
- VS Code Thunder Client extension

### Hot Tips

1. **Backend changes:** Uvicorn auto-reloads when you save Python files
2. **Frontend changes:** Next.js auto-reloads when you save TypeScript/React files
3. **Database changes:** View immediately in Supabase Table Editor
4. **Auth issues:** Check Supabase Dashboard → Authentication → Users
5. **Add print statements:** Use `print()` in Python or `console.log()` in TypeScript for debugging
6. **Check logs:** Backend logs in terminal, frontend logs in browser console
7. **Supabase logs:** Supabase Dashboard → Logs & API to see all requests

---

## Deployment Later (When Ready)

When you're ready to deploy:

1. **Database:** Use [Render PostgreSQL](https://render.com) (free tier) or [Supabase](https://supabase.com) (free tier)
2. **Backend:** Deploy to [Render](https://render.com) (free tier) or [Railway](https://railway.app)
3. **Frontend:** Deploy to [Vercel](https://vercel.com) (free tier)

But for now, **stay local** and focus on building the MVP! 🚀

---

**Document Status:** Local Development Guide  
**Target:** Solo developer building MVP  
**Timeline:** 4 weeks to functional MVP  
**Owner:** You!
