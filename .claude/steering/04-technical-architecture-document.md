# Technical Architecture Document - Production
# Prompt Workbench

**Version:** 1.0  
**Last Updated:** October 15, 2025  
**Status:** Pre-Development

---

## Table of Contents

1. [Technology Stack Overview](#technology-stack-overview)
2. [System Architecture](#system-architecture)
3. [Infrastructure & Deployment](#infrastructure--deployment)
4. [Database Schema](#database-schema)
5. [API Design](#api-design)
6. [Frontend Architecture](#frontend-architecture)
7. [Backend Architecture](#backend-architecture)
8. [Security & Compliance](#security--compliance)
9. [Performance & Scalability](#performance--scalability)
10. [Development Workflow](#development-workflow)
11. [Testing Strategy](#testing-strategy)
12. [Monitoring & Observability](#monitoring--observability)

---

## Technology Stack Overview

### Core Stack

```
┌─────────────────────────────────────────────┐
│              FRONTEND                        │
│  Next.js 14 + React 18 + TypeScript         │
│  TailwindCSS + Shadcn/ui                    │
│  React Query + Zustand                      │
└─────────────────────────────────────────────┘
                    ↕ HTTP/WebSocket
┌─────────────────────────────────────────────┐
│              BACKEND API                     │
│  FastAPI + Python 3.12                      │
│  Pydantic v2 + SQLAlchemy 2.0               │
└─────────────────────────────────────────────┘
                    ↕
┌─────────────────────────────────────────────┐
│              DATABASE                        │
│  PostgreSQL 16 (Supabase)                   │
│  Redis 7 (Upstash)                          │
└─────────────────────────────────────────────┘
                    ↕
┌─────────────────────────────────────────────┐
│          INFRASTRUCTURE                      │
│  AWS (ECS Fargate, S3, CloudFront)          │
│  Vercel (Frontend)                          │
└─────────────────────────────────────────────┘
```

### Detailed Technology Choices

| Category | Technology | Reasoning |
|----------|-----------|-----------|
| **Frontend Framework** | Next.js 14 (App Router) | SSR for SEO, API routes, great DX, Vercel integration |
| **UI Framework** | React 18 | Industry standard, great ecosystem, TypeScript support |
| **Styling** | TailwindCSS + Shadcn/ui | Rapid development, consistent design system, accessible |
| **State Management** | Zustand + React Query | Simple, performant, server state separation |
| **Backend Framework** | FastAPI | Modern Python, async support, auto docs, great typing |
| **Database** | PostgreSQL 16 | Robust, ACID compliance, JSON support, great tooling |
| **Database Hosting** | Supabase | Managed Postgres, real-time, auth, edge functions |
| **Caching** | Redis (Upstash) | Session management, rate limiting, job queues |
| **File Storage** | AWS S3 | Reliable, cost-effective, CDN integration |
| **CDN** | CloudFront | Low latency, global distribution, S3 integration |
| **Container Runtime** | AWS ECS Fargate | Serverless containers, auto-scaling, no server mgmt |
| **Frontend Hosting** | Vercel | Optimized for Next.js, edge functions, easy deploys |
| **Auth** | Supabase Auth | Built-in, secure, social logins, MFA ready |
| **Email** | Resend | Developer-friendly, reliable, great API |
| **Monitoring** | Sentry + Axiom | Error tracking + log aggregation |
| **Analytics** | PostHog | Product analytics, feature flags, self-hostable |

### Alternative Considerations

**Considered but NOT chosen:**

| Alternative | Why NOT Chosen |
|-------------|----------------|
| Django | FastAPI is more modern, better async, auto API docs |
| Firebase | Vendor lock-in, less SQL flexibility, pricing concerns |
| Railway/Render | Less mature than AWS for production, scaling concerns |
| Clerk | More expensive than Supabase Auth, lock-in |
| MongoDB | Need strong relational data, ACID compliance critical |

---

## System Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         USER                                 │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                    CLOUDFLARE                                │
│              (DNS + DDoS Protection)                         │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        ↓                         ↓
┌──────────────────┐    ┌──────────────────────┐
│   VERCEL EDGE    │    │   CLOUDFRONT CDN     │
│  (Next.js App)   │    │   (Static Assets)    │
└────────┬─────────┘    └──────────────────────┘
         │
         ↓
┌─────────────────────────────────────────────────────────────┐
│              AWS APPLICATION LOAD BALANCER                   │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────┐
│                  ECS FARGATE CLUSTER                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   FastAPI   │  │   FastAPI   │  │   FastAPI   │         │
│  │   Task 1    │  │   Task 2    │  │   Task 3    │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┬──────────────┐
        ↓            ↓            ↓              ↓
┌──────────────┐ ┌─────────┐ ┌─────────┐ ┌────────────────┐
│  SUPABASE    │ │  REDIS  │ │  AWS S3 │ │  LLM PROVIDERS │
│  (Postgres)  │ │ (Upstash)│ │         │ │  (External)    │
└──────────────┘ └─────────┘ └─────────┘ └────────────────┘
```

### Component Interaction Flow

**User Creates and Runs a Prompt:**

```
1. User (Browser)
   ↓ HTTPS
2. Vercel Edge (Next.js)
   ↓ Server-side fetch
3. AWS ALB → ECS Fargate (FastAPI)
   ↓ Check auth, validate input
4. PostgreSQL (Supabase)
   ↓ Fetch prompt template
5. FastAPI (Template Engine)
   ↓ Inject variables, build final prompt
6. LLM Provider API (OpenAI/Anthropic/Google)
   ↓ Stream response
7. FastAPI (WebSocket)
   ↓ Stream to client
8. Browser (Display + Save to DB)
```

---

## Infrastructure & Deployment

### AWS Infrastructure Components

#### 1. **Compute (ECS Fargate)**

**Service Configuration:**
```yaml
# ecs-task-definition.json
{
  "family": "prompt-workbench-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",      # 1 vCPU
  "memory": "2048",   # 2 GB
  "containerDefinitions": [
    {
      "name": "fastapi-app",
      "image": "YOUR_ECR_REPO/prompt-workbench:latest",
      "portMappings": [{"containerPort": 8000, "protocol": "tcp"}],
      "environment": [
        {"name": "ENV", "value": "production"},
        {"name": "DATABASE_URL", "valueFrom": "arn:aws:secretsmanager:..."}
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/prompt-workbench",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "api"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3
      }
    }
  ]
}
```

**Auto-scaling Configuration:**
```python
# Target tracking scaling
- Metric: CPU Utilization
  Target: 70%
  Scale out: Add 1 task
  Scale in: Remove 1 task
  Min tasks: 2
  Max tasks: 10
```

#### 2. **Load Balancer (ALB)**

```yaml
# Application Load Balancer
Type: Application
Scheme: internet-facing
IP address type: ipv4

Listeners:
  - Port: 443 (HTTPS)
    Protocol: HTTPS
    SSL Certificate: ACM Certificate
    Default action: Forward to target group

Target Group:
  - Protocol: HTTP
  - Port: 8000
  - Health check path: /health
  - Health check interval: 30s
  - Unhealthy threshold: 2
```

#### 3. **Storage (S3)**

**Bucket Structure:**
```
prompt-workbench-production/
├── user-uploads/
│   ├── {user_id}/
│   │   ├── {upload_id}.{ext}
├── run-outputs/
│   ├── {user_id}/
│   │   ├── {run_id}.json
├── exports/
│   ├── {user_id}/
│   │   ├── {export_id}.csv
```

**Bucket Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowCloudFrontAccess",
      "Effect": "Allow",
      "Principal": {
        "Service": "cloudfront.amazonaws.com"
      },
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::prompt-workbench-production/*"
    }
  ]
}
```

#### 4. **CDN (CloudFront)**

```yaml
# CloudFront Distribution
Origins:
  - S3 Bucket: prompt-workbench-production
    Origin Access Control: Enabled
    
Behaviors:
  - PathPattern: /assets/*
    CachingPolicy: CacheOptimized
    ResponseHeadersPolicy: CORS-With-Preflight
    ViewerProtocolPolicy: redirect-to-https
    
  - PathPattern: /api/*
    CachingPolicy: CachingDisabled
    OriginRequestPolicy: AllViewer
    ViewerProtocolPolicy: https-only

Cache Policies:
  - MaxTTL: 31536000 (1 year for assets)
  - Compression: Enabled (gzip, brotli)
```

### Supabase Configuration

**Database Setup:**
```sql
-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- for full-text search

-- Row Level Security (RLS)
ALTER TABLE prompts ENABLE ROW LEVEL SECURITY;
ALTER TABLE runs ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "Users can view own prompts"
  ON prompts FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own prompts"
  ON prompts FOR INSERT
  WITH CHECK (auth.uid() = user_id);
```

**Edge Functions (Optional for future):**
```typescript
// supabase/functions/validate-api-key/index.ts
import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

serve(async (req) => {
  const { provider, apiKey } = await req.json()
  
  // Validate API key by pinging provider
  const isValid = await testApiKey(provider, apiKey)
  
  return new Response(
    JSON.stringify({ valid: isValid }),
    { headers: { "Content-Type": "application/json" } },
  )
})
```

### Redis (Upstash) Configuration

**Use Cases:**
1. **Session Storage**: User sessions, JWT blacklisting
2. **Rate Limiting**: API request quotas per user/IP
3. **Job Queue**: Background tasks (email sending, exports)
4. **Caching**: Frequently accessed prompts, user settings

**Connection:**
```python
# backend/core/redis.py
import redis.asyncio as redis
from app.core.config import settings

redis_client = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    max_connections=10,
)

# Rate limiting example
async def check_rate_limit(user_id: str, limit: int = 100) -> bool:
    key = f"rate_limit:{user_id}"
    count = await redis_client.incr(key)
    
    if count == 1:
        await redis_client.expire(key, 3600)  # 1 hour window
    
    return count <= limit
```

---

## Database Schema

### ERD (Entity Relationship Diagram)

```
┌─────────────────┐         ┌─────────────────┐
│     users       │         │  workspaces     │
├─────────────────┤         ├─────────────────┤
│ id (PK)         │─────────│ id (PK)         │
│ email           │    ┌────│ name            │
│ created_at      │    │    │ created_at      │
└─────────────────┘    │    └─────────────────┘
         │             │              │
         │             │              │
         ├─────────────┘              │
         │                            │
         ↓                            ↓
┌─────────────────┐         ┌─────────────────┐
│  user_workspace │         │  api_keys       │
├─────────────────┤         ├─────────────────┤
│ user_id (FK)    │         │ id (PK)         │
│ workspace_id(FK)│         │ workspace_id(FK)│
│ role            │         │ provider        │
└─────────────────┘         │ encrypted_key   │
         │                  │ created_at      │
         │                  └─────────────────┘
         │
         ↓
┌─────────────────┐         ┌─────────────────┐
│    prompts      │────────→│   snippets      │
├─────────────────┤         ├─────────────────┤
│ id (PK)         │         │ id (PK)         │
│ workspace_id(FK)│         │ workspace_id(FK)│
│ name            │         │ name            │
│ content         │         │ content         │
│ variables       │         │ category        │
│ tags            │         │ is_team_shared  │
│ created_at      │         │ created_at      │
│ version         │         └─────────────────┘
└─────────────────┘
         │
         │
         ↓
┌─────────────────┐
│     flows       │
├─────────────────┤
│ id (PK)         │
│ workspace_id(FK)│
│ name            │
│ nodes           │ (JSONB)
│ edges           │ (JSONB)
│ created_at      │
└─────────────────┘
         │
         │
         ↓
┌─────────────────┐
│      runs       │
├─────────────────┤
│ id (PK)         │
│ workspace_id(FK)│
│ prompt_id (FK)  │ (nullable)
│ flow_id (FK)    │ (nullable)
│ inputs          │ (JSONB)
│ outputs         │ (JSONB)
│ status          │
│ tokens_used     │
│ cost            │
│ started_at      │
│ completed_at    │
└─────────────────┘
```

### SQL Schema Definitions

```sql
-- Users table (managed by Supabase Auth)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Workspaces (teams)
CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    plan TEXT DEFAULT 'free' CHECK (plan IN ('free', 'personal', 'business', 'enterprise')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- User-Workspace relationship (many-to-many)
CREATE TABLE user_workspaces (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    role TEXT DEFAULT 'member' CHECK (role IN ('owner', 'admin', 'member', 'viewer')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, workspace_id)
);

-- API Keys (encrypted)
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    provider TEXT NOT NULL CHECK (provider IN ('openai', 'anthropic', 'google', 'cohere')),
    encrypted_key TEXT NOT NULL,  -- Encrypted with AES-256
    is_active BOOLEAN DEFAULT TRUE,
    last_tested_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(workspace_id, provider)
);

-- Prompts
CREATE TABLE prompts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    content TEXT NOT NULL,
    variables JSONB DEFAULT '[]',  -- [{name: "topic", type: "text", default: ""}]
    tags TEXT[] DEFAULT '{}',
    model_provider TEXT,
    model_name TEXT,
    version INTEGER DEFAULT 1,
    parent_id UUID REFERENCES prompts(id),  -- For version history
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Snippets
CREATE TABLE snippets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,  -- Used in @snippet-name syntax
    content TEXT NOT NULL,
    category TEXT,
    is_team_shared BOOLEAN DEFAULT FALSE,
    created_by UUID REFERENCES users(id),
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
    nodes JSONB NOT NULL,  -- [{id, type, data: {promptId, modelProvider, modelName}}]
    edges JSONB NOT NULL,  -- [{id, source, target}]
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Runs (execution history)
CREATE TABLE runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    prompt_id UUID REFERENCES prompts(id) ON DELETE SET NULL,
    flow_id UUID REFERENCES flows(id) ON DELETE SET NULL,
    inputs JSONB NOT NULL,  -- {variable1: "value1", ...}
    outputs JSONB,  -- {result: "...", nodeOutputs: {...}}
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    error_message TEXT,
    tokens_used INTEGER,
    cost DECIMAL(10, 6),
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    created_by UUID REFERENCES users(id),
    CHECK (prompt_id IS NOT NULL OR flow_id IS NOT NULL)  -- One of them must be set
);

-- Indexes for performance
CREATE INDEX idx_prompts_workspace ON prompts(workspace_id);
CREATE INDEX idx_prompts_tags ON prompts USING GIN(tags);
CREATE INDEX idx_prompts_search ON prompts USING GIN(to_tsvector('english', name || ' ' || COALESCE(content, '')));
CREATE INDEX idx_flows_workspace ON flows(workspace_id);
CREATE INDEX idx_runs_workspace ON runs(workspace_id);
CREATE INDEX idx_runs_created ON runs(created_at DESC);
CREATE INDEX idx_snippets_workspace ON snippets(workspace_id);

-- Full-text search function
CREATE OR REPLACE FUNCTION search_prompts(
    search_query TEXT,
    workspace_uuid UUID
)
RETURNS TABLE (
    id UUID,
    name TEXT,
    content TEXT,
    rank REAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p.id,
        p.name,
        p.content,
        ts_rank(to_tsvector('english', p.name || ' ' || p.content), plainto_tsquery('english', search_query)) as rank
    FROM prompts p
    WHERE 
        p.workspace_id = workspace_uuid
        AND to_tsvector('english', p.name || ' ' || p.content) @@ plainto_tsquery('english', search_query)
    ORDER BY rank DESC;
END;
$$ LANGUAGE plpgsql;
```

### Pydantic Models (Python)

```python
# backend/app/models/prompt.py
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from uuid import UUID

class VariableDefinition(BaseModel):
    name: str
    type: str = "text"  # text, number, boolean, list
    default: Optional[str] = None
    required: bool = True

class PromptBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    content: str = Field(..., min_length=1)
    variables: List[VariableDefinition] = []
    tags: List[str] = []
    model_provider: Optional[str] = None
    model_name: Optional[str] = None

class PromptCreate(PromptBase):
    pass

class PromptUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    content: Optional[str] = None
    variables: Optional[List[VariableDefinition]] = None
    tags: Optional[List[str]] = None
    model_provider: Optional[str] = None
    model_name: Optional[str] = None

class PromptInDB(PromptBase):
    id: UUID
    workspace_id: UUID
    version: int
    parent_id: Optional[UUID] = None
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class PromptResponse(PromptInDB):
    pass

# backend/app/models/run.py
class RunCreate(BaseModel):
    prompt_id: Optional[UUID] = None
    flow_id: Optional[UUID] = None
    inputs: dict = Field(..., description="Variable values")

class RunResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    prompt_id: Optional[UUID]
    flow_id: Optional[UUID]
    inputs: dict
    outputs: Optional[dict]
    status: str
    error_message: Optional[str]
    tokens_used: Optional[int]
    cost: Optional[float]
    started_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True
```

---

## API Design

### API Structure

```
/api/v1/
├── /auth/
│   ├── POST   /register
│   ├── POST   /login
│   ├── POST   /logout
│   └── GET    /me
├── /workspaces/
│   ├── GET    /
│   ├── POST   /
│   ├── GET    /{id}
│   ├── PATCH  /{id}
│   └── DELETE /{id}
├── /api-keys/
│   ├── GET    /
│   ├── POST   /
│   ├── PATCH  /{id}
│   ├── DELETE /{id}
│   └── POST   /{id}/test
├── /prompts/
│   ├── GET    /
│   ├── POST   /
│   ├── GET    /{id}
│   ├── PATCH  /{id}
│   ├── DELETE /{id}
│   ├── GET    /{id}/versions
│   ├── POST   /{id}/duplicate
│   └── POST   /{id}/run
├── /snippets/
│   ├── GET    /
│   ├── POST   /
│   ├── GET    /{id}
│   ├── PATCH  /{id}
│   └── DELETE /{id}
├── /flows/
│   ├── GET    /
│   ├── POST   /
│   ├── GET    /{id}
│   ├── PATCH  /{id}
│   ├── DELETE /{id}
│   └── POST   /{id}/run
├── /runs/
│   ├── GET    /
│   ├── GET    /{id}
│   ├── POST   /{id}/cancel
│   └── GET    /{id}/stream (WebSocket)
└── /search/
    ├── GET    /prompts?q={query}
    └── GET    /snippets?q={query}
```

### Example API Endpoints

#### 1. Create Prompt

**Request:**
```http
POST /api/v1/prompts
Content-Type: application/json
Authorization: Bearer {jwt_token}

{
  "name": "Blog Post Generator",
  "description": "Generate blog posts on any topic",
  "content": "You are a @role-content-writer.\n\nCreate a blog post about {{topic}} in a {{tone}} tone.\n\nStructure:\n- Introduction\n- 3 main points\n- Conclusion",
  "variables": [
    {"name": "topic", "type": "text", "required": true},
    {"name": "tone", "type": "text", "default": "professional"}
  ],
  "tags": ["content", "blog", "marketing"],
  "model_provider": "openai",
  "model_name": "gpt-4o"
}
```

**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "workspace_id": "123e4567-e89b-12d3-a456-426614174000",
  "name": "Blog Post Generator",
  "description": "Generate blog posts on any topic",
  "content": "You are a @role-content-writer...",
  "variables": [...],
  "tags": ["content", "blog", "marketing"],
  "model_provider": "openai",
  "model_name": "gpt-4o",
  "version": 1,
  "created_by": "user-uuid",
  "created_at": "2025-10-15T10:30:00Z",
  "updated_at": "2025-10-15T10:30:00Z"
}
```

#### 2. Run Prompt

**Request:**
```http
POST /api/v1/prompts/550e8400-e29b-41d4-a716-446655440000/run
Content-Type: application/json
Authorization: Bearer {jwt_token}

{
  "inputs": {
    "topic": "AI in Healthcare",
    "tone": "informative"
  }
}
```

**Response (Streaming via SSE):**
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive

data: {"type": "status", "status": "running", "run_id": "run-uuid"}

data: {"type": "chunk", "content": "# AI in Healthcare\n\n"}

data: {"type": "chunk", "content": "Artificial Intelligence is"}

data: {"type": "chunk", "content": " transforming healthcare..."}

data: {"type": "done", "run_id": "run-uuid", "tokens_used": 523, "cost": 0.0052}
```

#### 3. Run Flow (Multi-Step)

**Request:**
```http
POST /api/v1/flows/flow-uuid/run
Content-Type: application/json
Authorization: Bearer {jwt_token}

{
  "inputs": {
    "topic": "AI in Healthcare"
  }
}
```

**Response (WebSocket):**
```json
// Connection established
{"type": "connected", "run_id": "run-uuid"}

// Node 1 starts
{"type": "node_start", "node_id": "node-1", "node_name": "Research"}

// Node 1 streaming
{"type": "node_chunk", "node_id": "node-1", "content": "..."}

// Node 1 complete
{"type": "node_complete", "node_id": "node-1", "output": "..."}

// Node 2 starts
{"type": "node_start", "node_id": "node-2", "node_name": "Outline"}

// Node 2 streaming
{"type": "node_chunk", "node_id": "node-2", "content": "..."}

// Node 2 complete
{"type": "node_complete", "node_id": "node-2", "output": "..."}

// Flow complete
{"type": "flow_complete", "run_id": "run-uuid", "total_tokens": 1250, "total_cost": 0.0125}
```

### FastAPI Implementation

```python
# backend/app/api/v1/endpoints/prompts.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.core.deps import get_current_user, get_db
from app.models.prompt import PromptCreate, PromptResponse, PromptUpdate
from app.models.user import User
from app.crud import prompt as crud_prompt

router = APIRouter()

@router.post("/", response_model=PromptResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt(
    prompt_in: PromptCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PromptResponse:
    """Create a new prompt in the workspace."""
    prompt = await crud_prompt.create(
        db=db,
        obj_in=prompt_in,
        workspace_id=current_user.default_workspace_id,
        user_id=current_user.id,
    )
    return prompt

@router.get("/", response_model=List[PromptResponse])
async def list_prompts(
    skip: int = 0,
    limit: int = 100,
    tags: str = None,
    search: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[PromptResponse]:
    """List all prompts in workspace with optional filters."""
    prompts = await crud_prompt.get_multi_by_workspace(
        db=db,
        workspace_id=current_user.default_workspace_id,
        skip=skip,
        limit=limit,
        tags=tags.split(",") if tags else None,
        search=search,
    )
    return prompts

@router.get("/{prompt_id}", response_model=PromptResponse)
async def get_prompt(
    prompt_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PromptResponse:
    """Get a specific prompt by ID."""
    prompt = await crud_prompt.get(db=db, id=prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    if prompt.workspace_id != current_user.default_workspace_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    return prompt

@router.patch("/{prompt_id}", response_model=PromptResponse)
async def update_prompt(
    prompt_id: UUID,
    prompt_in: PromptUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PromptResponse:
    """Update a prompt (creates new version)."""
    prompt = await crud_prompt.get(db=db, id=prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    if prompt.workspace_id != current_user.default_workspace_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Create new version
    updated_prompt = await crud_prompt.update_with_version(
        db=db,
        db_obj=prompt,
        obj_in=prompt_in,
        user_id=current_user.id,
    )
    return updated_prompt

@router.post("/{prompt_id}/run")
async def run_prompt(
    prompt_id: UUID,
    run_in: RunCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Execute a prompt with given inputs (streaming response)."""
    from app.services.llm_service import run_prompt_streaming
    from fastapi.responses import StreamingResponse
    
    prompt = await crud_prompt.get(db=db, id=prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Return streaming response
    return StreamingResponse(
        run_prompt_streaming(
            db=db,
            prompt=prompt,
            inputs=run_in.inputs,
            user_id=current_user.id,
        ),
        media_type="text/event-stream",
    )
```

---

## Frontend Architecture

### Next.js App Structure

```
frontend/
├── app/
│   ├── (auth)/
│   │   ├── login/
│   │   │   └── page.tsx
│   │   └── register/
│   │       └── page.tsx
│   ├── (dashboard)/
│   │   ├── prompts/
│   │   │   ├── page.tsx           # List view
│   │   │   ├── new/
│   │   │   │   └── page.tsx       # Create new
│   │   │   └── [id]/
│   │   │       ├── page.tsx       # Edit/view
│   │   │       └── run/
│   │   │           └── page.tsx   # Run interface
│   │   ├── flows/
│   │   │   ├── page.tsx
│   │   │   ├── new/
│   │   │   │   └── page.tsx
│   │   │   └── [id]/
│   │   │       ├── page.tsx       # Canvas editor
│   │   │       └── run/
│   │   │           └── page.tsx
│   │   ├── snippets/
│   │   │   └── page.tsx
│   │   ├── runs/
│   │   │   ├── page.tsx           # History
│   │   │   └── [id]/
│   │   │       └── page.tsx       # Run detail
│   │   ├── settings/
│   │   │   ├── page.tsx           # General
│   │   │   ├── api-keys/
│   │   │   │   └── page.tsx
│   │   │   └── team/
│   │   │       └── page.tsx
│   │   └── layout.tsx             # Dashboard layout
│   ├── layout.tsx                 # Root layout
│   └── page.tsx                   # Landing page
├── components/
│   ├── ui/                        # Shadcn components
│   │   ├── button.tsx
│   │   ├── input.tsx
│   │   ├── dialog.tsx
│   │   └── ...
│   ├── prompts/
│   │   ├── prompt-editor.tsx      # WYSIWYG editor
│   │   ├── prompt-list.tsx
│   │   ├── prompt-card.tsx
│   │   ├── variable-form.tsx      # Auto-generated form
│   │   └── run-output.tsx
│   ├── flows/
│   │   ├── canvas.tsx             # React Flow wrapper
│   │   ├── node-types/
│   │   │   ├── prompt-node.tsx
│   │   │   ├── input-node.tsx
│   │   │   └── output-node.tsx
│   │   ├── flow-toolbar.tsx
│   │   └── node-settings-panel.tsx
│   ├── snippets/
│   │   ├── snippet-picker.tsx     # @ autocomplete
│   │   ├── snippet-list.tsx
│   │   └── snippet-form.tsx
│   └── layout/
│       ├── sidebar.tsx
│       ├── header.tsx
│       └── command-palette.tsx
├── lib/
│   ├── api/
│   │   ├── client.ts              # Axios instance
│   │   ├── prompts.ts             # API functions
│   │   ├── flows.ts
│   │   ├── runs.ts
│   │   └── snippets.ts
│   ├── hooks/
│   │   ├── use-prompts.ts         # React Query hooks
│   │   ├── use-flows.ts
│   │   ├── use-runs.ts
│   │   └── use-websocket.ts
│   ├── stores/
│   │   ├── auth-store.ts          # Zustand stores
│   │   ├── canvas-store.ts
│   │   └── editor-store.ts
│   └── utils/
│       ├── prompt-parser.ts       # Parse {{}} and @
│       ├── template-engine.ts     # Inject variables
│       └── syntax-highlighter.ts
├── styles/
│   └── globals.css
├── public/
│   └── ...
└── package.json
```

### Key React Components

#### 1. Prompt Editor (WYSIWYG)

```typescript
// components/prompts/prompt-editor.tsx
"use client"

import { useState, useCallback } from "react"
import { useEditor, EditorContent } from "@tiptap/react"
import StarterKit from "@tiptap/starter-kit"
import { Variable } from "./extensions/variable"
import { Snippet } from "./extensions/snippet"

interface PromptEditorProps {
  initialContent?: string
  onChange?: (content: string) => void
}

export function PromptEditor({ initialContent, onChange }: PromptEditorProps) {
  const editor = useEditor({
    extensions: [
      StarterKit,
      Variable.configure({
        suggestion: {
          char: "{{",
          // Autocomplete logic
        },
      }),
      Snippet.configure({
        suggestion: {
          char: "@",
          // Autocomplete logic
        },
      }),
    ],
    content: initialContent,
    onUpdate: ({ editor }) => {
      onChange?.(editor.getHTML())
    },
  })

  return (
    <div className="border rounded-lg p-4 min-h-[300px]">
      <EditorContent editor={editor} />
    </div>
  )
}
```

#### 2. Flow Canvas (React Flow)

```typescript
// components/flows/canvas.tsx
"use client"

import { useCallback } from "react"
import ReactFlow, {
  Node,
  Edge,
  addEdge,
  Background,
  Controls,
  MiniMap,
  Connection,
  useNodesState,
  useEdgesState,
} from "reactflow"
import "reactflow/dist/style.css"

import { PromptNode } from "./node-types/prompt-node"
import { useCanvasStore } from "@/lib/stores/canvas-store"

const nodeTypes = {
  prompt: PromptNode,
}

interface CanvasProps {
  flowId: string
}

export function Canvas({ flowId }: CanvasProps) {
  const { nodes: initialNodes, edges: initialEdges } = useCanvasStore()
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((eds) => addEdge(connection, eds))
    },
    [setEdges]
  )

  return (
    <div className="w-full h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        nodeTypes={nodeTypes}
        fitView
      >
        <Background />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  )
}
```

#### 3. Variable Form (Auto-Generated)

```typescript
// components/prompts/variable-form.tsx
"use client"

import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import * as z from "zod"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Form, FormField, FormItem, FormLabel, FormControl } from "@/components/ui/form"

interface Variable {
  name: string
  type: "text" | "number" | "boolean"
  required: boolean
  default?: string
}

interface VariableFormProps {
  variables: Variable[]
  onSubmit: (data: Record<string, any>) => void
}

export function VariableForm({ variables, onSubmit }: VariableFormProps) {
  // Dynamically build Zod schema
  const schema = z.object(
    variables.reduce((acc, variable) => {
      let fieldSchema: any = z.string()
      
      if (variable.type === "number") {
        fieldSchema = z.coerce.number()
      }
      
      if (!variable.required) {
        fieldSchema = fieldSchema.optional()
      }
      
      acc[variable.name] = fieldSchema
      return acc
    }, {} as Record<string, any>)
  )

  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: variables.reduce((acc, v) => {
      acc[v.name] = v.default || ""
      return acc
    }, {} as Record<string, any>),
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        {variables.map((variable) => (
          <FormField
            key={variable.name}
            control={form.control}
            name={variable.name}
            render={({ field }) => (
              <FormItem>
                <FormLabel>
                  {variable.name}
                  {variable.required && <span className="text-red-500">*</span>}
                </FormLabel>
                <FormControl>
                  {variable.type === "text" ? (
                    <Textarea {...field} />
                  ) : (
                    <Input type={variable.type} {...field} />
                  )}
                </FormControl>
              </FormItem>
            )}
          />
        ))}
        <Button type="submit">Run Prompt →</Button>
      </form>
    </Form>
  )
}
```

### State Management

```typescript
// lib/stores/canvas-store.ts
import { create } from "zustand"
import { Node, Edge } from "reactflow"

interface CanvasStore {
  nodes: Node[]
  edges: Edge[]
  selectedNode: string | null
  addNode: (node: Node) => void
  removeNode: (nodeId: string) => void
  setSelectedNode: (nodeId: string | null) => void
}

export const useCanvasStore = create<CanvasStore>((set) => ({
  nodes: [],
  edges: [],
  selectedNode: null,
  addNode: (node) => set((state) => ({ nodes: [...state.nodes, node] })),
  removeNode: (nodeId) =>
    set((state) => ({
      nodes: state.nodes.filter((n) => n.id !== nodeId),
      edges: state.edges.filter((e) => e.source !== nodeId && e.target !== nodeId),
    })),
  setSelectedNode: (nodeId) => set({ selectedNode: nodeId }),
}))
```

### API Client (React Query)

```typescript
// lib/hooks/use-prompts.ts
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { api } from "@/lib/api/client"
import { Prompt, PromptCreate, PromptUpdate } from "@/types"

export function usePrompts() {
  return useQuery({
    queryKey: ["prompts"],
    queryFn: () => api.prompts.list(),
  })
}

export function usePrompt(id: string) {
  return useQuery({
    queryKey: ["prompts", id],
    queryFn: () => api.prompts.get(id),
    enabled: !!id,
  })
}

export function useCreatePrompt() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: PromptCreate) => api.prompts.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompts"] })
    },
  })
}

export function useUpdatePrompt(id: string) {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (data: PromptUpdate) => api.prompts.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompts"] })
      queryClient.invalidateQueries({ queryKey: ["prompts", id] })
    },
  })
}
```

---

## Backend Architecture

### FastAPI Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app initialization
│   ├── core/
│   │   ├── config.py              # Settings (Pydantic BaseSettings)
│   │   ├── security.py            # JWT, password hashing
│   │   ├── deps.py                # Dependency injection
│   │   └── redis.py               # Redis client
│   ├── api/
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── router.py          # API router aggregator
│   │   │   └── endpoints/
│   │   │       ├── auth.py
│   │   │       ├── prompts.py
│   │   │       ├── flows.py
│   │   │       ├── runs.py
│   │   │       ├── snippets.py
│   │   │       └── api_keys.py
│   ├── models/                    # Pydantic models (request/response)
│   │   ├── user.py
│   │   ├── workspace.py
│   │   ├── prompt.py
│   │   ├── flow.py
│   │   ├── run.py
│   │   └── snippet.py
│   ├── schemas/                   # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── workspace.py
│   │   ├── prompt.py
│   │   ├── flow.py
│   │   ├── run.py
│   │   └── snippet.py
│   ├── crud/                      # Database operations
│   │   ├── base.py                # Generic CRUD base class
│   │   ├── prompt.py
│   │   ├── flow.py
│   │   ├── run.py
│   │   └── snippet.py
│   ├── services/                  # Business logic
│   │   ├── llm_service.py         # LLM provider integrations
│   │   ├── template_service.py    # Variable injection, snippet parsing
│   │   ├── flow_service.py        # Flow execution orchestration
│   │   └── encryption_service.py  # API key encryption
│   ├── db/
│   │   ├── session.py             # Database session management
│   │   └── init_db.py             # Database initialization
│   └── utils/
│       ├── prompt_parser.py       # Parse {{}} and @ syntax
│       └── cost_calculator.py     # Token/cost estimation
├── tests/
│   ├── conftest.py
│   ├── test_api/
│   └── test_services/
├── alembic/                       # Database migrations
│   ├── versions/
│   └── env.py
├── Dockerfile
├── requirements.txt
├── pyproject.toml
└── .env.example
```

### Core Services

#### 1. LLM Service (Multi-Provider)

```python
# backend/app/services/llm_service.py
from typing import AsyncGenerator, Dict, Any
from abc import ABC, abstractmethod
import openai
import anthropic
import google.generativeai as genai

class LLMProvider(ABC):
    @abstractmethod
    async def generate_stream(
        self,
        prompt: str,
        model: str,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Stream generated text from LLM."""
        pass

class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str):
        self.client = openai.AsyncOpenAI(api_key=api_key)
    
    async def generate_stream(
        self,
        prompt: str,
        model: str = "gpt-4o",
        **kwargs
    ) -> AsyncGenerator[str, None]:
        stream = await self.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            stream=True,
            **kwargs
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
    
    async def generate_stream(
        self,
        prompt: str,
        model: str = "claude-sonnet-4-20250514",
        **kwargs
    ) -> AsyncGenerator[str, None]:
        async with self.client.messages.stream(
            model=model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        ) as stream:
            async for text in stream.text_stream:
                yield text

class GoogleProvider(LLMProvider):
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.client = genai.GenerativeModel("gemini-pro")
    
    async def generate_stream(
        self,
        prompt: str,
        model: str = "gemini-pro",
        **kwargs
    ) -> AsyncGenerator[str, None]:
        response = await self.client.generate_content_async(
            prompt,
            stream=True,
            **kwargs
        )
        
        async for chunk in response:
            yield chunk.text

# Factory
class LLMService:
    def __init__(self):
        self.providers: Dict[str, LLMProvider] = {}
    
    def register_provider(self, name: str, api_key: str):
        if name == "openai":
            self.providers[name] = OpenAIProvider(api_key)
        elif name == "anthropic":
            self.providers[name] = AnthropicProvider(api_key)
        elif name == "google":
            self.providers[name] = GoogleProvider(api_key)
        else:
            raise ValueError(f"Unknown provider: {name}")
    
    async def generate(
        self,
        provider: str,
        prompt: str,
        model: str,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        if provider not in self.providers:
            raise ValueError(f"Provider {provider} not configured")
        
        async for chunk in self.providers[provider].generate_stream(
            prompt, model, **kwargs
        ):
            yield chunk
```

#### 2. Template Service (Variable Injection)

```python
# backend/app/services/template_service.py
import re
from typing import Dict, List, Tuple
from app.models.prompt import VariableDefinition

class TemplateService:
    VARIABLE_PATTERN = r"\{\{(\w+)\}\}"
    SNIPPET_PATTERN = r"@([\w-]+)"
    
    def parse_variables(self, content: str) -> List[str]:
        """Extract all {{variable}} names from prompt."""
        return re.findall(self.VARIABLE_PATTERN, content)
    
    def parse_snippets(self, content: str) -> List[str]:
        """Extract all @snippet names from prompt."""
        return re.findall(self.SNIPPET_PATTERN, content)
    
    async def inject_variables(
        self,
        content: str,
        variables: Dict[str, Any]
    ) -> str:
        """Replace {{variables}} with actual values."""
        result = content
        for var_name, var_value in variables.items():
            pattern = f"{{{{{var_name}}}}}"
            result = result.replace(pattern, str(var_value))
        return result
    
    async def inject_snippets(
        self,
        content: str,
        snippets: Dict[str, str]
    ) -> str:
        """Replace @snippets with their content."""
        result = content
        for snippet_name, snippet_content in snippets.items():
            pattern = f"@{snippet_name}"
            result = result.replace(pattern, snippet_content)
        return result
    
    async def build_prompt(
        self,
        template: str,
        variables: Dict[str, Any],
        snippets: Dict[str, str]
    ) -> str:
        """Build final prompt by injecting snippets and variables."""
        # First inject snippets (they might contain variables)
        with_snippets = await self.inject_snippets(template, snippets)
        
        # Then inject variables
        final_prompt = await self.inject_variables(with_snippets, variables)
        
        return final_prompt
```

#### 3. Flow Execution Service

```python
# backend/app/services/flow_service.py
from typing import Dict, Any, AsyncGenerator
import json
from app.services.llm_service import LLMService
from app.services.template_service import TemplateService

class FlowExecutionService:
    def __init__(self, llm_service: LLMService, template_service: TemplateService):
        self.llm_service = llm_service
        self.template_service = template_service
    
    async def execute_flow(
        self,
        flow: Dict[str, Any],
        inputs: Dict[str, Any],
        workspace_api_keys: Dict[str, str]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute a flow node by node, yielding progress events."""
        
        nodes = {node["id"]: node for node in flow["nodes"]}
        edges = flow["edges"]
        
        # Build execution order (topological sort)
        execution_order = self._topological_sort(nodes, edges)
        
        # Track outputs for each node
        node_outputs: Dict[str, str] = {}
        
        for node_id in execution_order:
            node = nodes[node_id]
            
            yield {
                "type": "node_start",
                "node_id": node_id,
                "node_name": node["data"]["name"]
            }
            
            # Build prompt for this node
            prompt_template = node["data"]["content"]
            
            # Get inputs for this node (from previous nodes)
            node_inputs = self._get_node_inputs(
                node_id, edges, node_outputs, inputs
            )
            
            # Inject variables
            final_prompt = await self.template_service.build_prompt(
                prompt_template,
                node_inputs,
                {}  # Snippets already resolved
            )
            
            # Execute LLM call
            provider = node["data"]["model_provider"]
            model = node["data"]["model_name"]
            
            # Register provider with API key
            self.llm_service.register_provider(
                provider,
                workspace_api_keys[provider]
            )
            
            # Stream output
            full_output = ""
            async for chunk in self.llm_service.generate(
                provider, final_prompt, model
            ):
                yield {
                    "type": "node_chunk",
                    "node_id": node_id,
                    "content": chunk
                }
                full_output += chunk
            
            # Save node output
            node_outputs[node_id] = full_output
            
            yield {
                "type": "node_complete",
                "node_id": node_id,
                "output": full_output
            }
        
        yield {
            "type": "flow_complete",
            "outputs": node_outputs
        }
    
    def _topological_sort(
        self,
        nodes: Dict[str, Any],
        edges: List[Dict[str, Any]]
    ) -> List[str]:
        """Sort nodes in execution order."""
        # Build adjacency list
        graph = {node_id: [] for node_id in nodes.keys()}
        in_degree = {node_id: 0 for node_id in nodes.keys()}
        
        for edge in edges:
            graph[edge["source"]].append(edge["target"])
            in_degree[edge["target"]] += 1
        
        # Kahn's algorithm
        queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            node_id = queue.pop(0)
            result.append(node_id)
            
            for neighbor in graph[node_id]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        if len(result) != len(nodes):
            raise ValueError("Flow contains a cycle")
        
        return result
    
    def _get_node_inputs(
        self,
        node_id: str,
        edges: List[Dict[str, Any]],
        node_outputs: Dict[str, str],
        initial_inputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get input variables for a node from previous outputs."""
        inputs = initial_inputs.copy()
        
        # Find edges that target this node
        incoming_edges = [e for e in edges if e["target"] == node_id]
        
        for edge in incoming_edges:
            source_id = edge["source"]
            if source_id in node_outputs:
                # Use special {{previous_output}} variable
                inputs["previous_output"] = node_outputs[source_id]
        
        return inputs
```

---

## Security & Compliance

### API Key Encryption

```python
# backend/app/services/encryption_service.py
from cryptography.fernet import Fernet
from app.core.config import settings

class EncryptionService:
    def __init__(self):
        # Load encryption key from environment (rotate regularly)
        self.cipher = Fernet(settings.ENCRYPTION_KEY.encode())
    
    def encrypt_api_key(self, api_key: str) -> str:
        """Encrypt API key for storage."""
        return self.cipher.encrypt(api_key.encode()).decode()
    
    def decrypt_api_key(self, encrypted_key: str) -> str:
        """Decrypt API key for use."""
        return self.cipher.decrypt(encrypted_key.encode()).decode()

# Usage in CRUD
async def create_api_key(
    db: AsyncSession,
    workspace_id: UUID,
    provider: str,
    api_key: str
) -> APIKey:
    encryption_service = EncryptionService()
    encrypted_key = encryption_service.encrypt_api_key(api_key)
    
    db_obj = APIKey(
        workspace_id=workspace_id,
        provider=provider,
        encrypted_key=encrypted_key
    )
    db.add(db_obj)
    await db.commit()
    await db.refresh(db_obj)
    return db_obj
```

### Rate Limiting

```python
# backend/app/core/rate_limit.py
from fastapi import Request, HTTPException, status
from app.core.redis import redis_client

async def rate_limit_middleware(request: Request, call_next):
    """Global rate limiting middleware."""
    
    # Get user ID from JWT
    user_id = request.state.user_id if hasattr(request.state, "user_id") else None
    
    if user_id:
        # Check user-specific rate limit
        key = f"rate_limit:{user_id}"
        count = await redis_client.incr(key)
        
        if count == 1:
            await redis_client.expire(key, 3600)  # 1 hour window
        
        # Free tier: 50 runs/hour, Personal: 500 runs/hour
        limit = await get_user_rate_limit(user_id)
        
        if count > limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Upgrade your plan for more runs."
            )
    
    response = await call_next(request)
    return response
```

### Authentication (Supabase JWT)

```python
# backend/app/core/security.py
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Validate JWT token and return user info."""
    token = credentials.credentials
    
    try:
        # Decode Supabase JWT
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated"
        )
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
        
        return {"id": user_id, "email": payload.get("email")}
    
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
```

---

## Performance & Scalability

### Caching Strategy

```python
# backend/app/core/cache.py
import json
from functools import wraps
from app.core.redis import redis_client

def cache(ttl: int = 300):
    """Cache decorator for frequently accessed data."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Build cache key from function name and args
            cache_key = f"cache:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Try to get from cache
            cached = await redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            
            # If not cached, call function
            result = await func(*args, **kwargs)
            
            # Store in cache
            await redis_client.setex(
                cache_key,
                ttl,
                json.dumps(result, default=str)
            )
            
            return result
        return wrapper
    return decorator

# Usage
@cache(ttl=600)  # Cache for 10 minutes
async def get_workspace_prompts(workspace_id: UUID):
    # Expensive DB query
    pass
```

### Database Optimization

```python
# backend/app/crud/prompt.py
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

async def get_prompt_with_relations(
    db: AsyncSession,
    prompt_id: UUID
) -> Prompt:
    """Fetch prompt with all relations in one query (avoid N+1)."""
    stmt = (
        select(Prompt)
        .options(
            selectinload(Prompt.workspace),
            selectinload(Prompt.creator),
            joinedload(Prompt.versions)
        )
        .where(Prompt.id == prompt_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
```

### Horizontal Scaling

- **ECS Fargate auto-scaling**: Scale based on CPU/memory
- **Database connection pooling**: SQLAlchemy async pool
- **Redis for distributed state**: Session management, rate limiting
- **Stateless API**: No local state, can scale horizontally

---

## Development Workflow

### Local Development Setup

```bash
# Clone repo
git clone https://github.com/your-org/prompt-workbench.git
cd prompt-workbench

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

# Copy env file and configure
cp .env.example .env
# Edit .env with local Supabase credentials

# Run database migrations
alembic upgrade head

# Start backend
uvicorn app.main:app --reload --port 8000

# Frontend setup (new terminal)
cd ../frontend
npm install
cp .env.local.example .env.local
# Edit .env.local with API URL

# Start frontend
npm run dev
```

### Environment Variables

```bash
# backend/.env
ENV=development
DEBUG=True

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/prompt_workbench
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_JWT_SECRET=your-jwt-secret

# Redis
REDIS_URL=redis://localhost:6379

# Encryption
ENCRYPTION_KEY=your-32-byte-base64-key  # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# AWS (for production)
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=us-east-1
S3_BUCKET=prompt-workbench-dev

# Monitoring
SENTRY_DSN=
AXIOM_API_KEY=
```

```bash
# frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
```

### Git Workflow

```bash
# Feature branch workflow
git checkout -b feature/prompt-editor
# Make changes
git add .
git commit -m "feat: add WYSIWYG prompt editor"
git push origin feature/prompt-editor
# Create PR on GitHub
```

### CI/CD Pipeline (GitHub Actions)

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  test-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      - run: pip install -r backend/requirements.txt
      - run: pytest backend/tests

  test-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '20'
      - run: cd frontend && npm ci
      - run: cd frontend && npm run test

  deploy-backend:
    needs: [test-backend]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      - name: Build and push Docker image
        run: |
          aws ecr get-login-password | docker login --username AWS --password-stdin ${{ secrets.ECR_REGISTRY }}
          docker build -t prompt-workbench:${{ github.sha }} backend/
          docker tag prompt-workbench:${{ github.sha }} ${{ secrets.ECR_REGISTRY }}/prompt-workbench:latest
          docker push ${{ secrets.ECR_REGISTRY }}/prompt-workbench:latest
      - name: Deploy to ECS
        run: |
          aws ecs update-service --cluster prompt-workbench --service api --force-new-deployment

  deploy-frontend:
    needs: [test-frontend]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
          vercel-args: '--prod'
```

---

## Testing Strategy

### Backend Tests

```python
# tests/test_api/test_prompts.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_create_prompt(client: AsyncClient, auth_headers: dict):
    response = await client.post(
        "/api/v1/prompts",
        json={
            "name": "Test Prompt",
            "content": "You are a {{role}}. Write about {{topic}}.",
            "variables": [
                {"name": "role", "type": "text"},
                {"name": "topic", "type": "text"}
            ]
        },
        headers=auth_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Prompt"
    assert len(data["variables"]) == 2

@pytest.mark.asyncio
async def test_run_prompt(client: AsyncClient, auth_headers: dict):
    # Create prompt
    create_response = await client.post(
        "/api/v1/prompts",
        json={"name": "Test", "content": "Say hello {{name}}"},
        headers=auth_headers
    )
    prompt_id = create_response.json()["id"]
    
    # Run prompt
    run_response = await client.post(
        f"/api/v1/prompts/{prompt_id}/run",
        json={"inputs": {"name": "World"}},
        headers=auth_headers
    )
    assert run_response.status_code == 200
```

### Frontend Tests

```typescript
// components/prompts/__tests__/prompt-editor.test.tsx
import { render, screen, fireEvent } from "@testing-library/react"
import { PromptEditor } from "../prompt-editor"

describe("PromptEditor", () => {
  it("renders editor with initial content", () => {
    render(<PromptEditor initialContent="Hello {{name}}" />)
    expect(screen.getByText(/Hello/)).toBeInTheDocument()
  })

  it("detects variables from content", () => {
    const onChange = jest.fn()
    render(<PromptEditor onChange={onChange} />)
    
    const editor = screen.getByRole("textbox")
    fireEvent.input(editor, { target: { innerHTML: "Hello {{name}}" } })
    
    // Should call onChange with detected variable
    expect(onChange).toHaveBeenCalledWith(expect.stringContaining("{{name}}"))
  })
})
```

---

## Monitoring & Observability

### Error Tracking (Sentry)

```python
# backend/app/main.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn=settings.SENTRY_DSN,
    integrations=[FastApiIntegration()],
    traces_sample_rate=0.1,  # 10% of transactions
    environment=settings.ENV,
)
```

### Logging (Axiom)

```python
# backend/app/core/logger.py
import logging
import axiom
from app.core.config import settings

axiom_logger = axiom.Client(settings.AXIOM_API_KEY)

def log_event(event: str, data: dict):
    """Log structured event to Axiom."""
    axiom_logger.ingest(
        dataset="prompt-workbench",
        events=[{
            "event": event,
            "timestamp": datetime.utcnow().isoformat(),
            **data
        }]
    )

# Usage
log_event("prompt_run", {
    "user_id": user_id,
    "prompt_id": prompt_id,
    "provider": "openai",
    "tokens": 523,
    "duration_ms": 1250
})
```

### Metrics Dashboard

Track key metrics in Axiom:
- **API latency** (p50, p95, p99)
- **Error rate** (4xx, 5xx)
- **LLM usage** (tokens, cost per provider)
- **User activity** (active users, runs per day)
- **Performance** (database query time, cache hit rate)

---

## Deployment Checklist

### Pre-Launch
- [ ] Set up production AWS infrastructure
- [ ] Configure Supabase production project
- [ ] Set up Redis (Upstash) production
- [ ] Generate and store encryption keys
- [ ] Configure Sentry error tracking
- [ ] Set up Axiom logging
- [ ] Configure domain and SSL (CloudFlare)
- [ ] Set up backups (Supabase automated)
- [ ] Load test API (target: 100 req/s)
- [ ] Security audit (OWASP Top 10)
- [ ] Penetration testing (API keys, auth)

### Launch Day
- [ ] Deploy backend to ECS
- [ ] Deploy frontend to Vercel
- [ ] Run database migrations
- [ ] Verify health checks
- [ ] Monitor error rates
- [ ] Test critical user flows
- [ ] Enable rate limiting
- [ ] Set up alerts (PagerDuty)

### Post-Launch
- [ ] Monitor user feedback
- [ ] Track performance metrics
- [ ] Iterate on top bugs
- [ ] Scale infrastructure as needed

---

**Document Status:** Living document, updated as architecture evolves  
**Next Review:** After alpha testing  
**Owner:** Engineering Team
