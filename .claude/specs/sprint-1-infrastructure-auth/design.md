# Design Document
# Sprint 1: Infrastructure & Authentication

**Version:** 1.0
**Sprint Duration:** Week 1 (Phase 0)
**Status:** Draft

---

## Overview

### Purpose
This design document specifies the technical implementation for Sprint 1, which establishes the foundational infrastructure and authentication system for Prompt Workbench. The sprint creates a secure, scalable architecture that supports rapid feature development in subsequent sprints.

### Goals
1. **Solid Foundation**: Establish project structure and development patterns
2. **Secure Authentication**: Implement production-ready auth using Supabase
3. **Developer Experience**: Enable fast local development and testing
4. **Scalability**: Design for future growth from day one
5. **Maintainability**: Follow best practices and clean architecture principles

### Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Backend Framework | FastAPI | Modern, async-first, excellent type safety, auto-generated docs |
| Frontend Framework | Next.js 14 (App Router) | SSR capabilities, great DX, Vercel integration, modern patterns |
| Authentication | Supabase Auth | Managed service, production-ready, reduces custom code, MFA ready |
| Database | Supabase PostgreSQL | Managed Postgres, real-time capabilities, built-in auth integration |
| Styling | TailwindCSS + Shadcn/ui | Rapid development, consistent design system, accessible components |
| State Management | Zustand | Simple, performant, less boilerplate than Redux |
| API Client | Axios + React Query | Declarative data fetching, caching, automatic retries |

---

## Architecture

### High-Level System Architecture

```mermaid
graph TB
    subgraph "User's Browser"
        Browser[Next.js App<br/>localhost:3000]
    end

    subgraph "Local Backend"
        API[FastAPI Server<br/>localhost:8000]
        Health[/health endpoint]
        Docs[/docs - OpenAPI]
    end

    subgraph "Supabase Cloud"
        Auth[Supabase Auth<br/>JWT Tokens]
        DB[(PostgreSQL 16<br/>Database)]
        RLS[Row Level Security]
    end

    Browser -->|HTTP/HTTPS| API
    Browser -->|Auth Requests| Auth
    API -->|Query/Write| DB
    API -->|Verify JWT| Auth
    DB -->|Enforce| RLS

    style Browser fill:#e1f5ff
    style API fill:#fff4e1
    style Auth fill:#e8f5e9
    style DB fill:#f3e5f5
```

### Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend as Next.js Frontend
    participant Supabase as Supabase Auth
    participant Backend as FastAPI Backend
    participant DB as PostgreSQL

    User->>Frontend: Navigate to /register
    Frontend->>User: Display registration form
    User->>Frontend: Submit email + password
    Frontend->>Supabase: signUp(email, password)
    Supabase->>DB: Create user record
    Supabase-->>Frontend: Return JWT tokens
    Frontend->>Frontend: Store tokens

    Note over Supabase,DB: Trigger: Create profile + workspace

    DB->>DB: Insert into profiles
    DB->>DB: Insert into workspaces

    Frontend->>User: Redirect to /prompts

    User->>Frontend: Access protected route
    Frontend->>Frontend: Get stored JWT
    Frontend->>Backend: API request + JWT header
    Backend->>Supabase: Verify JWT token
    Supabase-->>Backend: Token valid, user_id
    Backend->>DB: Query with user context
    DB-->>Backend: Return data
    Backend-->>Frontend: Return response
    Frontend->>User: Display protected content
```

### Directory Structure

```
prompt-workbench/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app initialization
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py              # Pydantic settings
│   │   │   ├── security.py            # JWT verification
│   │   │   └── deps.py                # Dependency injection
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── __init__.py
│   │   │       ├── router.py          # API router
│   │   │       └── endpoints/
│   │   │           └── auth.py        # Auth endpoints
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── user.py                # Pydantic models
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── user.py                # SQLAlchemy models
│   │   ├── crud/
│   │   │   ├── __init__.py
│   │   │   └── user.py                # Database operations
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   └── auth_service.py        # Supabase integration
│   │   └── db/
│   │       ├── __init__.py
│   │       └── session.py             # Database session
│   ├── tests/
│   │   └── test_api/
│   │       └── test_auth.py
│   ├── alembic/
│   │   ├── versions/
│   │   └── env.py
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
│   │   │   │   └── page.tsx           # Placeholder
│   │   │   └── layout.tsx             # Dashboard layout
│   │   ├── layout.tsx                 # Root layout
│   │   └── page.tsx                   # Landing/redirect
│   ├── components/
│   │   ├── ui/                        # Shadcn components
│   │   │   ├── button.tsx
│   │   │   ├── input.tsx
│   │   │   ├── label.tsx
│   │   │   └── form.tsx
│   │   └── layout/
│   │       ├── header.tsx
│   │       └── sidebar.tsx
│   ├── lib/
│   │   ├── supabase/
│   │   │   └── client.ts              # Supabase client
│   │   ├── api/
│   │   │   └── client.ts              # Axios instance
│   │   ├── hooks/
│   │   │   └── use-auth.ts            # Auth hooks
│   │   └── stores/
│   │       └── auth-store.ts          # Zustand store
│   ├── package.json
│   ├── .env.local.example
│   └── .env.local
├── .github/
│   └── workflows/
│       └── ci.yml
├── README.md
└── .gitignore
```

---

## Components and Interfaces

### Backend Components

#### 1. Main Application (app/main.py)

**Responsibility**: Initialize FastAPI app, configure middleware, include routers

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.router import api_router

app = FastAPI(
    title="Prompt Workbench API",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

**Dependencies**: None
**Interfaces**: HTTP endpoints

---

#### 2. Configuration (app/core/config.py)

**Responsibility**: Manage application settings using Pydantic

```python
from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache

class Settings(BaseSettings):
    # App
    APP_NAME: str = "Prompt Workbench"
    DEBUG: bool = True
    ENV: str = "development"

    # Supabase
    SUPABASE_URL: str
    SUPABASE_KEY: str                    # anon public key
    SUPABASE_SERVICE_KEY: str            # service_role key
    SUPABASE_JWT_SECRET: str             # JWT verification

    # Database
    DATABASE_URL: str                    # PostgreSQL connection string

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

**Dependencies**: Environment variables
**Interfaces**: Configuration access throughout app

---

#### 3. Security & Authentication (app/core/security.py)

**Responsibility**: JWT token verification, user authentication

```python
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import get_settings

settings = get_settings()
security = HTTPBearer()

async def verify_token(token: str) -> dict:
    """Verify Supabase JWT token and return payload."""
    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated"
        )
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        return {"user_id": user_id, "email": payload.get("email")}
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Dependency to get current authenticated user."""
    token = credentials.credentials
    return await verify_token(token)
```

**Dependencies**: jose, fastapi
**Interfaces**: Provides authentication dependency for protected endpoints

---

#### 4. Supabase Service (app/services/auth_service.py)

**Responsibility**: Interface with Supabase Auth for registration/login

```python
from supabase import create_client, Client
from app.core.config import get_settings

settings = get_settings()

class SupabaseAuthService:
    def __init__(self):
        self.client: Client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_KEY
        )

    async def sign_up(self, email: str, password: str) -> dict:
        """Register new user."""
        response = self.client.auth.sign_up({
            "email": email,
            "password": password
        })
        if response.user is None:
            raise ValueError("Registration failed")
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token
        }

    async def sign_in(self, email: str, password: str) -> dict:
        """Authenticate existing user."""
        response = self.client.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        if response.session is None:
            raise ValueError("Invalid credentials")
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token
        }

    async def sign_out(self) -> None:
        """Sign out current user."""
        self.client.auth.sign_out()

# Singleton instance
auth_service = SupabaseAuthService()
```

**Dependencies**: supabase-py
**Interfaces**: Authentication operations

---

#### 5. Authentication Endpoints (app/api/v1/endpoints/auth.py)

**Responsibility**: Expose authentication API endpoints

```python
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr
from app.services.auth_service import auth_service
from app.core.security import get_current_user

router = APIRouter()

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

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest):
    """Register a new user."""
    try:
        tokens = await auth_service.sign_up(request.email, request.password)
        return {**tokens, "token_type": "bearer"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    """Authenticate existing user."""
    try:
        tokens = await auth_service.sign_in(request.email, request.password)
        return {**tokens, "token_type": "bearer"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """Sign out current user."""
    await auth_service.sign_out()
    return {"message": "Logged out successfully"}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current user information."""
    return {
        "id": current_user["user_id"],
        "email": current_user["email"]
    }
```

**Dependencies**: FastAPI, auth_service
**Interfaces**: REST API endpoints

---

### Frontend Components

#### 1. Supabase Client (lib/supabase/client.ts)

**Responsibility**: Initialize Supabase client for frontend

```typescript
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!

export const supabase = createClient(supabaseUrl, supabaseAnonKey)
```

**Dependencies**: @supabase/supabase-js
**Interfaces**: Authentication, database access

---

#### 2. API Client (lib/api/client.ts)

**Responsibility**: Axios instance with auth token interceptor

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

// Add JWT token to requests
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
```

**Dependencies**: axios, supabase client
**Interfaces**: HTTP API calls

---

#### 3. Auth Store (lib/stores/auth-store.ts)

**Responsibility**: Global authentication state management

```typescript
import { create } from 'zustand'
import { User } from '@supabase/supabase-js'

interface AuthState {
  user: User | null
  loading: boolean
  setUser: (user: User | null) => void
  setLoading: (loading: boolean) => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,
  setUser: (user) => set({ user }),
  setLoading: (loading) => set({ loading }),
}))
```

**Dependencies**: zustand
**Interfaces**: Global state access

---

#### 4. Auth Hook (lib/hooks/use-auth.ts)

**Responsibility**: Custom hook for authentication operations

```typescript
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { supabase } from '@/lib/supabase/client'
import { useAuthStore } from '@/lib/stores/auth-store'

export function useAuth() {
  const router = useRouter()
  const { user, setUser, setLoading } = useAuthStore()

  useEffect(() => {
    // Check active session
    supabase.auth.getSession().then(({ data: { session } }) => {
      setUser(session?.user ?? null)
      setLoading(false)
    })

    // Listen for auth changes
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null)
    })

    return () => subscription.unsubscribe()
  }, [setUser, setLoading])

  const signOut = async () => {
    await supabase.auth.signOut()
    router.push('/login')
  }

  return { user, signOut }
}
```

**Dependencies**: supabase, zustand store
**Interfaces**: Authentication operations

---

#### 5. Login Page (app/(auth)/login/page.tsx)

**Responsibility**: User login interface

```typescript
'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { supabase } from '@/lib/supabase/client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

export default function LoginPage() {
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
      const { error } = await supabase.auth.signInWithPassword({
        email,
        password,
      })

      if (error) throw error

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

**Dependencies**: React, Next.js, Supabase, Shadcn components
**Interfaces**: User authentication

---

#### 6. Dashboard Layout (app/(dashboard)/layout.tsx)

**Responsibility**: Protected layout with header and sidebar

```typescript
'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/lib/hooks/use-auth'

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const router = useRouter()
  const { user, signOut } = useAuth()

  useEffect(() => {
    if (!user) {
      router.push('/login')
    }
  }, [user, router])

  if (!user) {
    return <div>Loading...</div>
  }

  return (
    <div className="flex h-screen">
      <aside className="w-64 border-r bg-gray-50 p-4">
        <h2 className="text-lg font-semibold">Prompt Workbench</h2>
        <nav className="mt-6 space-y-2">
          <a
            href="/prompts"
            className="block rounded px-3 py-2 hover:bg-gray-200"
          >
            Prompts
          </a>
          {/* More nav items in future sprints */}
        </nav>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="border-b p-4">
          <div className="flex items-center justify-between">
            <h1 className="text-xl font-semibold">Dashboard</h1>
            <div className="flex items-center gap-4">
              <span className="text-sm text-gray-600">{user.email}</span>
              <button
                onClick={signOut}
                className="text-sm text-blue-600 hover:underline"
              >
                Logout
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-auto p-6">{children}</main>
      </div>
    </div>
  )
}
```

**Dependencies**: React, Next.js, auth hook
**Interfaces**: Protected page wrapper

---

## Data Models

### Database Schema (Supabase PostgreSQL)

```sql
-- Users table (managed by Supabase Auth)
-- Located in auth.users schema, not directly accessible

-- Profiles table (extends auth.users)
CREATE TABLE public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Workspaces table
CREATE TABLE public.workspaces (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable Row Level Security
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workspaces ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "Users can view own profile"
  ON public.profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "Users can view own workspaces"
  ON public.workspaces FOR ALL
  USING (auth.uid() = user_id);

-- Trigger to create profile and workspace on signup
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

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE PROCEDURE public.handle_new_user();
```

### Entity Relationship Diagram

```mermaid
erDiagram
    AUTH_USERS ||--o{ PROFILES : extends
    AUTH_USERS ||--o{ WORKSPACES : owns

    AUTH_USERS {
        uuid id PK
        string email
        string encrypted_password
        timestamptz created_at
    }

    PROFILES {
        uuid id PK,FK
        string email
        timestamptz created_at
        timestamptz updated_at
    }

    WORKSPACES {
        uuid id PK
        string name
        uuid user_id FK
        timestamptz created_at
        timestamptz updated_at
    }
```

### Pydantic Models (Backend)

```python
# app/models/user.py
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from uuid import UUID

class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserLogin(UserBase):
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: UUID
    email: str

    class Config:
        from_attributes = True

class WorkspaceResponse(BaseModel):
    id: UUID
    name: str
    user_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True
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

| Status Code | Usage | Example |
|-------------|-------|---------|
| 200 OK | Successful request | Login successful |
| 201 Created | Resource created | User registered |
| 400 Bad Request | Invalid input | Invalid email format |
| 401 Unauthorized | Missing/invalid token | Token expired |
| 403 Forbidden | Insufficient permissions | Not your workspace |
| 404 Not Found | Resource doesn't exist | User not found |
| 422 Unprocessable Entity | Validation failed | Password too short |
| 500 Internal Server Error | Server error | Database connection failed |
| 503 Service Unavailable | Service down | Supabase unavailable |

### Error Handling Strategy

#### Backend Error Handling

```python
# Global exception handler
from fastapi import Request, status
from fastapi.responses import JSONResponse

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Log error
    print(f"Error: {str(exc)}")

    # Don't expose internal errors in production
    if settings.DEBUG:
        detail = str(exc)
    else:
        detail = "An internal error occurred"

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": detail}
    )

# Custom HTTP exception
from fastapi import HTTPException

def raise_auth_error(message: str = "Invalid credentials"):
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message
    )
```

#### Frontend Error Handling

```typescript
// Error boundary component
'use client'

import { useEffect } from 'react'

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string }
  reset: () => void
}) {
  useEffect(() => {
    console.error(error)
  }, [error])

  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="text-center">
        <h2 className="text-2xl font-bold">Something went wrong!</h2>
        <button
          onClick={reset}
          className="mt-4 rounded bg-blue-600 px-4 py-2 text-white"
        >
          Try again
        </button>
      </div>
    </div>
  )
}
```

---

## Testing Strategy

### Backend Testing

#### Unit Tests

**Location**: `backend/tests/test_api/test_auth.py`

```python
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_register_success():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "test@example.com", "password": "password123"}
        )
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

@pytest.mark.asyncio
async def test_login_success():
    async with AsyncClient(app=app, base_url="http://test") as client:
        # First register
        await client.post(
            "/api/v1/auth/register",
            json={"email": "test2@example.com", "password": "password123"}
        )

        # Then login
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "test2@example.com", "password": "password123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

@pytest.mark.asyncio
async def test_login_invalid_credentials():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrongpassword"}
        )
        assert response.status_code == 401

@pytest.mark.asyncio
async def test_protected_route_without_token():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 403  # No auth header
```

**Test Coverage Goals**: >80% for core auth logic

#### Integration Tests

Test full authentication flow:
1. Register → Login → Access protected endpoint → Logout
2. Token expiration handling
3. Database trigger (profile + workspace creation)

### Frontend Testing

#### Component Tests

**Location**: `frontend/components/__tests__/login-form.test.tsx`

```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import LoginPage from '@/app/(auth)/login/page'

jest.mock('@/lib/supabase/client', () => ({
  supabase: {
    auth: {
      signInWithPassword: jest.fn(),
    },
  },
}))

describe('LoginPage', () => {
  it('renders login form', () => {
    render(<LoginPage />)
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument()
  })

  it('shows error on invalid credentials', async () => {
    const { supabase } = require('@/lib/supabase/client')
    supabase.auth.signInWithPassword.mockResolvedValue({
      error: { message: 'Invalid credentials' }
    })

    render(<LoginPage />)

    fireEvent.change(screen.getByLabelText(/email/i), {
      target: { value: 'test@example.com' }
    })
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'wrongpassword' }
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(screen.getByText(/invalid credentials/i)).toBeInTheDocument()
    })
  })
})
```

### Manual Testing Checklist

**Authentication Flow**:
- [ ] Register new user with valid email and password
- [ ] Receive JWT tokens
- [ ] Profile and workspace created in database
- [ ] Login with registered credentials
- [ ] Access protected route (redirected if not logged in)
- [ ] Dashboard displays user email
- [ ] Logout successfully
- [ ] Redirected to login page after logout
- [ ] Cannot access protected routes after logout

**Error Scenarios**:
- [ ] Register with existing email (should fail)
- [ ] Register with invalid email format (should fail)
- [ ] Register with short password (should fail)
- [ ] Login with wrong password (should fail)
- [ ] Access protected route without token (should redirect)
- [ ] Access protected route with expired token (should redirect)

### Performance Testing

**Response Time Targets**:
- `/api/v1/auth/register`: <200ms (p95)
- `/api/v1/auth/login`: <200ms (p95)
- `/api/v1/auth/me`: <100ms (p95)
- Page load (login/register): <2 seconds

**Load Testing** (Future):
- Use Locust or k6 for load testing
- Target: 50 concurrent registrations/logins
- Target: 100 concurrent protected endpoint requests

---

## Security Considerations

### JWT Token Security

1. **Token Storage**:
   - Access tokens stored in memory (Supabase session)
   - Refresh tokens stored in httpOnly cookies (handled by Supabase)
   - Never store tokens in localStorage (XSS vulnerability)

2. **Token Expiration**:
   - Access token: 1 hour
   - Refresh token: 7 days
   - Automatic refresh handled by Supabase client

3. **Token Verification**:
   - Every protected endpoint verifies JWT signature
   - Checks token expiration
   - Extracts user_id from token payload

### Password Security

1. **Password Requirements**:
   - Minimum 6 characters (enforced by frontend and Supabase)
   - No maximum length (Supabase handles)
   - Bcrypt hashing (handled by Supabase Auth)

2. **Password Handling**:
   - Never logged or stored in plain text
   - Never sent in URLs or query parameters
   - Only sent over HTTPS in production

### CORS Configuration

```python
# Only allow requests from frontend
CORS_ORIGINS = [
    "http://localhost:3000",  # Development
    "https://yourdomain.com"  # Production (future)
]
```

### SQL Injection Prevention

- SQLAlchemy ORM handles parameterization
- Row Level Security (RLS) enforces data isolation
- Supabase manages auth.users table directly

### Environment Variables

**Never commit these to git**:
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `SUPABASE_SERVICE_KEY`
- `SUPABASE_JWT_SECRET`
- `DATABASE_URL`

**Use `.env.example` for documentation**:
```bash
# .env.example
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-key
SUPABASE_JWT_SECRET=your-jwt-secret
DATABASE_URL=postgresql://...
```

---

## Development Workflow

### Initial Setup

```bash
# 1. Clone repository
git clone <repo-url>
cd prompt-workbench

# 2. Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Supabase credentials

# 3. Run database migrations
alembic upgrade head

# 4. Start backend
uvicorn app.main:app --reload --port 8000

# 5. Frontend setup (new terminal)
cd ../frontend
npm install
cp .env.local.example .env.local
# Edit .env.local with your Supabase credentials

# 6. Start frontend
npm run dev

# 7. Access application
# Frontend: http://localhost:3000
# Backend API docs: http://localhost:8000/docs
```

### Git Workflow

```bash
# 1. Create feature branch
git checkout -b feature/sprint-1-setup

# 2. Make changes
# ... code ...

# 3. Commit with conventional commits
git add .
git commit -m "feat: add authentication endpoints"

# 4. Push and create PR
git push origin feature/sprint-1-setup
```

### CI/CD Pipeline

**GitHub Actions** (`.github/workflows/ci.yml`):

```yaml
name: CI

on:
  pull_request:
    branches: [main]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      - run: |
          cd backend
          pip install -r requirements.txt
          pytest tests/

  frontend-lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '20'
      - run: |
          cd frontend
          npm ci
          npm run lint
```

---

## Deployment Considerations (Future)

### Environment Variables by Environment

| Variable | Development | Production |
|----------|-------------|------------|
| `DEBUG` | `true` | `false` |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | `["https://yourdomain.com"]` |
| `DATABASE_URL` | Local Supabase | Production Supabase |

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "add profiles table"

# Apply migration (dev)
alembic upgrade head

# Apply migration (prod)
# Run via deployment pipeline
```

---

## Success Criteria

Sprint 1 is complete when:

1. ✅ Backend API running on `localhost:8000`
2. ✅ Frontend app running on `localhost:3000`
3. ✅ User can register and login
4. ✅ JWT tokens issued and verified
5. ✅ Protected routes require authentication
6. ✅ Dashboard layout displays after login
7. ✅ Database schema created with RLS
8. ✅ Profile and workspace auto-created on signup
9. ✅ CI pipeline runs on pull requests
10. ✅ All tests pass
11. ✅ API documentation accessible at `/docs`
12. ✅ No critical bugs or security issues

---

## Next Steps (Sprint 2)

After Sprint 1 completion, Sprint 2 will add:
- Prompt CRUD endpoints
- Prompt editor component
- Variable detection (`{{variable}}`)
- Tag management
- Search functionality

---

**Document Status:** Ready for Review
**Next Step:** Task list creation (after approval)
**Owner:** Development Team
