# Implementation Plan
# Sprint 1: Infrastructure & Authentication

**Version:** 1.0
**Sprint Duration:** Week 1
**Status:** Ready for Execution

---

## Task Overview

This implementation plan breaks down Sprint 1 into actionable coding tasks. Tasks are organized sequentially to build the infrastructure and authentication system from the ground up. Each task should be completed one at a time, with testing and validation before moving to the next.

**Total Estimated Hours:** 40-50 hours

---

## Tasks

### 1. Backend Project Setup

- [x] **1.1 Initialize FastAPI project structure**
  - Create `backend/` directory with subdirectories: `app/`, `tests/`, `alembic/`
  - Create `app/` subdirectories: `core/`, `api/v1/`, `models/`, `schemas/`, `crud/`, `services/`, `db/`
  - Create `__init__.py` files in all Python directories
  - Create `requirements.txt` with dependencies: `fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `pydantic`, `pydantic-settings`, `python-jose`, `supabase`, `pytest`, `httpx`
  - Create `.env.example` file with required environment variables
  - Create `.gitignore` for Python (include `.env`, `venv/`, `__pycache__/`)
  - _Requirements: 1.1_

- [x] **1.2 Create FastAPI application entry point**
  - Write `app/main.py` with FastAPI app initialization
  - Configure CORS middleware for `http://localhost:3000`
  - Add `/health` endpoint that returns `{"status": "healthy"}`
  - Configure OpenAPI documentation at `/docs`
  - Add global exception handler for 500 errors
  - Test: Run `uvicorn app.main:app --reload` and verify `/health` and `/docs` endpoints work
  - _Requirements: 1.1, 1.2_

- [x] **1.3 Implement configuration management**
  - Write `app/core/config.py` with Pydantic `Settings` class
  - Define settings: `APP_NAME`, `DEBUG`, `ENV`, `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_KEY`, `SUPABASE_JWT_SECRET`, `DATABASE_URL`, `CORS_ORIGINS`
  - Add `@lru_cache` decorator for singleton pattern
  - Validate required environment variables on startup
  - Test: Import settings and verify environment variables are loaded
  - _Requirements: 1.1, 1.5, 12.2_

---

### 2. Database Configuration

- [x] **2.1 Initialize Alembic for database migrations**
  - Run `alembic init alembic` to create migration directory
  - Configure `alembic.ini` with database URL from settings
  - Update `alembic/env.py` to use async SQLAlchemy
  - Import SQLAlchemy models in `env.py` for auto-detection
  - Test: Run `alembic revision --autogenerate -m "initial"` (should create empty migration)
  - _Requirements: 2.1, 2.5, 9.4_

- [x] **2.2 Create database session management**
  - Write `app/db/session.py` with async SQLAlchemy engine
  - Create `AsyncSession` factory with connection pooling (min=5, max=20)
  - Implement `get_db()` dependency for FastAPI endpoints
  - Add connection retry logic (3 attempts with exponential backoff)
  - Test: Create a simple test that connects to database and closes connection
  - _Requirements: 2.3, 2.4, 3.4_

- [x] **2.3 Create database schema with SQLAlchemy models**
  - Write `app/schemas/user.py` with `Profile` model (id, email, created_at, updated_at)
  - Write `app/schemas/workspace.py` with `Workspace` model (id, name, user_id, created_at, updated_at)
  - Add proper relationships and foreign keys
  - Create Alembic migration: `alembic revision --autogenerate -m "add profiles and workspaces"`
  - Apply migration: `alembic upgrade head`
  - Verify tables exist in Supabase dashboard
  - _Requirements: 2.2, 2.6_

- [x] **2.4 Configure Row Level Security policies in Supabase**
  - Write SQL script to enable RLS on `profiles` and `workspaces` tables
  - Create RLS policy: "Users can view own profile" on `profiles`
  - Create RLS policy: "Users can view own workspaces" on `workspaces`
  - Execute SQL in Supabase SQL Editor
  - Test: Verify RLS policies are active in Supabase dashboard
  - _Requirements: 2.6_

- [x] **2.5 Create database trigger for user signup**
  - Write SQL function `handle_new_user()` that:
    - Creates profile record in `profiles` table with user id and email
    - Creates default workspace in `workspaces` table with user id
  - Create trigger `on_auth_user_created` on `auth.users` table (AFTER INSERT)
  - Execute SQL in Supabase SQL Editor
  - Test: Register a new user and verify profile and workspace are auto-created
  - _Requirements: 3.1, 2.2_

---

### 3. Backend Authentication Implementation

- [x] **3.1 Implement JWT token verification**
  - Write `app/core/security.py` with `verify_token()` function
  - Use `python-jose` to decode JWT with Supabase JWT secret
  - Verify token signature and expiration
  - Extract `user_id` and `email` from token payload
  - Raise `HTTPException(401)` if token is invalid or expired
  - Test: Create unit test with valid and invalid JWT tokens
  - _Requirements: 3.3, 3.4, 4.6, 11.3_

- [x] **3.2 Create authentication dependency for protected endpoints**
  - Write `get_current_user()` dependency in `app/core/security.py`
  - Use FastAPI's `HTTPBearer` security scheme
  - Call `verify_token()` with bearer token from Authorization header
  - Return user dict `{"user_id": str, "email": str}`
  - Raise 401 if token is missing or invalid
  - Test: Create test endpoint that requires authentication and verify it works
  - _Requirements: 4.6, 8.1, 8.2_

- [x] **3.3 Implement Supabase Auth service**
  - Write `app/services/auth_service.py` with `SupabaseAuthService` class
  - Initialize Supabase client with URL and anon key from settings
  - Implement `sign_up(email, password)` method that calls `client.auth.sign_up()`
  - Implement `sign_in(email, password)` method that calls `client.auth.sign_in_with_password()`
  - Implement `sign_out()` method that calls `client.auth.sign_out()`
  - Return tokens dict: `{"access_token": str, "refresh_token": str}`
  - Handle Supabase errors and raise appropriate exceptions
  - Create singleton instance `auth_service`
  - Test: Write unit tests for each method with mocked Supabase client
  - _Requirements: 3.1, 3.2, 3.3, 3.6_

- [x] **3.4 Create Pydantic models for authentication**
  - Write `app/models/user.py` with request/response models:
    - `RegisterRequest`: email (EmailStr), password (str)
    - `LoginRequest`: email (EmailStr), password (str)
    - `TokenResponse`: access_token (str), refresh_token (str), token_type (str)
    - `UserResponse`: id (UUID), email (str)
  - Add validation: email format, password minimum 6 characters
  - Test: Create test cases for valid and invalid model data
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [x] **3.5 Implement authentication API endpoints**
  - Write `app/api/v1/endpoints/auth.py` with router
  - Implement `POST /register` endpoint:
    - Accept `RegisterRequest` body
    - Call `auth_service.sign_up()`
    - Return `TokenResponse` with 201 status
    - Handle errors and return 400 with validation details
  - Implement `POST /login` endpoint:
    - Accept `LoginRequest` body
    - Call `auth_service.sign_in()`
    - Return `TokenResponse` with 200 status
    - Handle errors and return 401 for invalid credentials
  - Implement `POST /logout` endpoint:
    - Require authentication with `Depends(get_current_user)`
    - Call `auth_service.sign_out()`
    - Return success message
  - Implement `GET /me` endpoint:
    - Require authentication with `Depends(get_current_user)`
    - Return `UserResponse` with user info from token
  - Test: Write integration tests for all endpoints
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_

- [x] **3.6 Include auth router in main API router**
  - Create `app/api/v1/router.py` with `api_router`
  - Include auth router with prefix `/auth` and tag "authentication"
  - Update `app/main.py` to include `api_router` with prefix `/api/v1`
  - Test: Verify all auth endpoints are accessible at `/api/v1/auth/*` via `/docs`
  - _Requirements: 1.1, 4.1_

---

### 4. Frontend Project Setup

- [x] **4.1 Initialize Next.js 14 project with TypeScript**
  - Run `npx create-next-app@latest frontend --typescript --tailwind --app --no-src-dir --import-alias "@/*"`
  - Select options: TypeScript (yes), ESLint (yes), Tailwind CSS (yes), App Router (yes)
  - Install additional dependencies: `@supabase/supabase-js`, `zustand`, `axios`, `react-hook-form`, `@hookform/resolvers`, `zod`
  - Create `.env.local.example` with: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_API_URL`
  - Update `.gitignore` to include `.env.local`
  - Test: Run `npm run dev` and verify app loads at `http://localhost:3000`
  - _Requirements: 5.1, 5.2, 5.3, 9.1_

- [x] **4.2 Initialize Shadcn/ui component library**
  - Run `npx shadcn-ui@latest init`
  - Configure: TypeScript (yes), Style (Default), Base color (Slate), CSS variables (yes)
  - Install base components: `npx shadcn-ui@latest add button input label form`
  - Verify `components.json` and `components/ui/` directory created
  - Test: Import Button component in a page and verify it renders with proper styling
  - _Requirements: 5.1, 5.4_

- [x] **4.3 Configure Tailwind CSS and global styles**
  - Update `tailwind.config.ts` with Shadcn theme configuration
  - Update `app/globals.css` with Tailwind directives and CSS variables
  - Add dark mode support (class-based)
  - Test: Verify Tailwind classes work and theme colors are applied
  - _Requirements: 5.1, 5.3_

---

### 5. Frontend Supabase Integration

- [x] **5.1 Create Supabase client**
  - Create `lib/supabase/` directory
  - Write `lib/supabase/client.ts` with Supabase client initialization
  - Use `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` from env
  - Export singleton `supabase` instance
  - Test: Import client in a component and verify no errors
  - _Requirements: 6.1, 6.2_

- [x] **5.2 Create API client with Axios**
  - Create `lib/api/` directory
  - Write `lib/api/client.ts` with Axios instance
  - Set base URL to `NEXT_PUBLIC_API_URL` (default: `http://localhost:8000`)
  - Add request interceptor to include JWT token from Supabase session
  - Add response interceptor to handle 401 errors (sign out and redirect to login)
  - Test: Make a test request and verify interceptors work
  - _Requirements: 6.3_

- [x] **5.3 Create Zustand auth store**
  - Create `lib/stores/` directory
  - Write `lib/stores/auth-store.ts` with auth state:
    - `user` (User | null)
    - `loading` (boolean)
    - `setUser` (function)
    - `setLoading` (function)
  - Test: Import store in a component and verify state updates
  - _Requirements: 6.2_

- [x] **5.4 Create custom auth hook**
  - Create `lib/hooks/` directory
  - Write `lib/hooks/use-auth.ts` with `useAuth()` hook
  - On mount: Get Supabase session and update auth store
  - Listen to `onAuthStateChange` events from Supabase
  - Implement `signOut()` function that signs out and redirects to login
  - Return `{ user, signOut }` from hook
  - Test: Use hook in a component and verify user state updates on login/logout
  - _Requirements: 6.2, 8.4_

---

### 6. Frontend Authentication UI

- [x] **6.1 Create login page**
  - Create `app/(auth)/login/` directory
  - Write `app/(auth)/login/page.tsx` with login form component
  - Add form fields: email (type="email"), password (type="password")
  - Add "Sign In" button with loading state
  - Add link to registration page
  - Implement form submission:
    - Validate email format and password not empty
    - Call `supabase.auth.signInWithPassword()`
    - Display error message if authentication fails
    - Redirect to `/prompts` on success
  - Style with Tailwind and Shadcn components (Button, Input, Label)
  - Test: Open `/login`, submit form, verify success/error states
  - _Requirements: 7.1, 7.2, 7.5, 7.6_

- [x] **6.2 Create registration page**
  - Create `app/(auth)/register/` directory
  - Write `app/(auth)/register/page.tsx` with registration form component
  - Add form fields: email (type="email"), password (type="password", min 6 chars)
  - Add password strength indicator
  - Add "Create Account" button with loading state
  - Add link to login page
  - Implement form submission:
    - Validate email format and password minimum 6 characters
    - Call `supabase.auth.signUp()`
    - Display error message if registration fails (e.g., "Email already exists")
    - Redirect to `/prompts` on success (or show success message if email confirmation required)
  - Style with Tailwind and Shadcn components
  - Test: Open `/register`, submit form, verify user created and redirected
  - _Requirements: 7.3, 7.4, 7.5, 7.6_

- [ ] **6.3 Add form validation and error handling**
  - Install and configure `react-hook-form` with `zod` for validation
  - Create validation schemas for login and register forms
  - Show validation errors below form fields with red border
  - Prevent form submission if validation fails
  - Display server error messages (invalid credentials, email exists, etc.)
  - Test: Submit forms with invalid data and verify validation errors display
  - _Requirements: 7.6, 11.3_

---

### 7. Protected Routes & Dashboard Layout

- [x] **7.1 Create dashboard layout with protected routing**
  - Create `app/(dashboard)/` directory
  - Write `app/(dashboard)/layout.tsx` with dashboard layout component
  - Use `useAuth()` hook to check if user is authenticated
  - Redirect to `/login` if user is not authenticated (use `useEffect` and `useRouter`)
  - Show loading state while checking authentication
  - Include sidebar navigation (placeholder links)
  - Include header with user email and logout button
  - Style with Tailwind CSS (flexbox layout, sidebar on left, main content on right)
  - Test: Try accessing dashboard routes without authentication, verify redirect
  - _Requirements: 8.1, 8.2, 8.3, 8.4_

- [ ] **7.2 Create header component**
  - Create `components/layout/` directory
  - Write `components/layout/header.tsx` with header component
  - Display app logo/name on left
  - Display user email and logout button on right
  - Implement logout click handler (calls `signOut()` from `useAuth`)
  - Style with Tailwind CSS (border-bottom, padding, flex layout)
  - Test: Verify header displays in dashboard and logout button works
  - _Requirements: 8.3, 8.4_

- [ ] **7.3 Create sidebar component**
  - Write `components/layout/sidebar.tsx` with sidebar component
  - Display app name at top
  - Add navigation links (placeholder for "Prompts" link)
  - Add active link styling (use `usePathname()` to detect active route)
  - Style with Tailwind CSS (fixed width, background color, vertical layout)
  - Test: Verify sidebar displays in dashboard with proper styling
  - _Requirements: 8.3_

- [x] **7.4 Create placeholder prompts page**
  - Create `app/(dashboard)/prompts/` directory
  - Write `app/(dashboard)/prompts/page.tsx` with placeholder content
  - Display heading "Prompts" and text "Prompt list will go here (Sprint 2)"
  - Use dashboard layout (wrapped automatically by `app/(dashboard)/layout.tsx`)
  - Test: Navigate to `/prompts` after login and verify placeholder content displays
  - _Requirements: 8.2, 8.3_

- [x] **7.5 Add root page redirect logic**
  - Update `app/page.tsx` to redirect based on auth state
  - If user is authenticated: redirect to `/prompts`
  - If user is not authenticated: redirect to `/login`
  - Use `useAuth()` hook and `useRouter()` for redirect
  - Test: Navigate to `/` and verify redirect works correctly
  - _Requirements: 8.1_

---

### 8. Testing

- [ ] **8.1 Write backend unit tests for authentication endpoints**
  - Create `tests/conftest.py` with pytest fixtures:
    - `client`: AsyncClient for testing
    - `test_user`: Test user credentials
  - Write `tests/test_api/test_auth.py` with test cases:
    - `test_register_success`: Verify user registration returns tokens
    - `test_register_duplicate_email`: Verify duplicate email returns error
    - `test_login_success`: Verify login with valid credentials returns tokens
    - `test_login_invalid_credentials`: Verify login with wrong password returns 401
    - `test_get_me_success`: Verify `/me` endpoint returns user info with valid token
    - `test_get_me_unauthorized`: Verify `/me` endpoint returns 401 without token
    - `test_logout_success`: Verify logout endpoint works
  - Run tests: `pytest tests/ -v`
  - Verify all tests pass
  - _Requirements: 3.1, 3.2, 3.3, 4.1-4.6, 10.1_

- [ ] **8.2 Write frontend component tests for login page**
  - Create `components/__tests__/` directory
  - Install testing dependencies: `@testing-library/react`, `@testing-library/jest-dom`, `jest`
  - Configure Jest for Next.js (create `jest.config.js` and `jest.setup.js`)
  - Write `app/(auth)/login/__tests__/page.test.tsx` with test cases:
    - `renders login form`: Verify email, password inputs and submit button render
    - `shows error on invalid credentials`: Mock failed login and verify error message
    - `redirects on success`: Mock successful login and verify redirect
  - Run tests: `npm test`
  - Verify all tests pass
  - _Requirements: 7.1, 7.2, 10.2_

- [ ] **8.3 Perform manual end-to-end testing**
  - Test complete registration flow:
    - Open `/register`
    - Enter email and password (min 6 chars)
    - Submit form
    - Verify redirect to `/prompts`
    - Verify profile and workspace created in database
  - Test complete login flow:
    - Open `/login`
    - Enter valid credentials
    - Submit form
    - Verify redirect to `/prompts`
    - Verify user email displayed in header
  - Test protected route access:
    - Logout
    - Try accessing `/prompts` directly
    - Verify redirect to `/login`
  - Test logout flow:
    - Login
    - Click logout button in header
    - Verify redirect to `/login`
    - Verify cannot access `/prompts` after logout
  - Document any bugs found and fix before marking task complete
  - _Requirements: All_

---

### 9. CI/CD Setup

- [x] **9.1 Create GitHub Actions workflow for CI**
  - Create `.github/workflows/` directory
  - Write `.github/workflows/ci.yml` with jobs:
    - `backend-tests`: Install Python deps, run pytest
    - `frontend-lint`: Install Node deps, run ESLint
  - Configure workflow to run on pull requests to `main` branch
  - Add job status badges to README (optional)
  - Test: Create a PR and verify CI runs and passes
  - _Requirements: 10.1, 10.2, 10.3_

- [x] **9.2 Configure ESLint for frontend**
  - Verify `.eslintrc.json` exists (created by create-next-app)
  - Add custom rules if needed (e.g., enforce consistent imports)
  - Run `npm run lint` and fix any issues
  - Test: Verify linting passes with no errors
  - _Requirements: 5.3, 10.1_

- [x] **9.3 Create README with setup instructions**
  - Write `README.md` in project root with sections:
    - Project overview
    - Prerequisites (Node.js 20+, Python 3.12+, Supabase account)
    - Backend setup instructions
    - Frontend setup instructions
    - Environment variables documentation
    - Running the application
    - Running tests
  - Include links to Supabase docs for account setup
  - Test: Follow README instructions on a fresh clone and verify setup works
  - _Requirements: 9.1_

---

## Completion Checklist

Sprint 1 is complete when all tasks are checked and:

- ✅ Backend API is running on `localhost:8000` with `/docs` accessible
- ✅ Frontend app is running on `localhost:3000`
- ✅ User can register a new account
- ✅ User can login with email and password
- ✅ User can access `/prompts` page after login
- ✅ User cannot access `/prompts` without authentication (redirects to login)
- ✅ User can logout successfully
- ✅ Dashboard layout displays with header and sidebar
- ✅ Profile and workspace are auto-created on signup
- ✅ Database tables have Row Level Security enabled
- ✅ All backend unit tests pass
- ✅ All frontend component tests pass
- ✅ CI pipeline runs on GitHub pull requests
- ✅ No critical bugs or security vulnerabilities
- ✅ README has complete setup instructions

---

## Notes for Execution

**Task Execution Guidelines:**
1. Execute tasks in order (top to bottom)
2. Complete one task fully before starting the next
3. Test each task immediately after implementation
4. Mark task as complete (`[x]`) only when fully working and tested
5. If a task is blocked, document the blocker and move to the next unblocked task

**Testing Approach:**
- Test each component/function as you build it
- Don't wait until the end to test
- Use print statements or debuggers for quick verification
- Write automated tests for critical paths

**Common Pitfalls:**
- Forgetting to add environment variables to `.env` and `.env.local`
- Not enabling RLS policies in Supabase (data leaks!)
- Hardcoding secrets instead of using environment variables
- Not handling errors properly (always show user-friendly messages)
- Skipping database migrations (run `alembic upgrade head` after schema changes)

**Time Estimates by Section:**
- Backend Setup (Tasks 1-2): 15-20 hours
- Backend Auth (Task 3): 10-12 hours
- Frontend Setup (Tasks 4-5): 8-10 hours
- Frontend Auth UI (Tasks 6-7): 10-12 hours
- Testing & CI (Tasks 8-9): 5-8 hours

---

**Document Status:** Ready for Execution
**Next Step:** Begin task execution starting with Task 1.1
**Owner:** Development Team
