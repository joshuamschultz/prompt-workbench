# Prompt Workbench

A modern prompt management and testing platform built with Next.js 15, FastAPI, and Supabase.

## Overview

Prompt Workbench is a full-stack application for managing, versioning, and testing LLM prompts. This repository contains both the frontend and backend implementations for Sprint 1: Infrastructure & Authentication.

## Features

### Sprint 1: Infrastructure & Authentication ✅
- ✅ User authentication (email/password)
- ✅ Secure session management with JWT tokens
- ✅ Protected dashboard routes
- ✅ Modern, responsive UI with Shadcn/ui components
- ✅ Database integration with Supabase PostgreSQL
- ✅ Row Level Security (RLS) for data isolation

### Sprint 2: Prompt Management ✅
- ✅ Prompt CRUD operations
- ✅ Variable detection and highlighting
- ✅ Tag system
- ✅ Search functionality
- ✅ Prompt library management

### Sprint 3: Variable System & LLM Integration ✅
- ✅ Template variable system with `{{variable}}` syntax
- ✅ Secure API key management (AES-256 encryption)
- ✅ Multi-provider LLM integration (OpenAI, Anthropic, Google)
- ✅ Real-time streaming responses (Server-Sent Events)
- ✅ Run history with cost/token tracking
- ✅ Variable validation and injection
- ✅ Automatic retry logic for transient failures

## Tech Stack

### Frontend
- **Framework**: Next.js 15 with App Router
- **Language**: TypeScript
- **Styling**: Tailwind CSS v4
- **UI Components**: Shadcn/ui
- **State Management**: Zustand
- **HTTP Client**: Axios
- **Authentication**: Supabase Auth

### Backend
- **Framework**: FastAPI
- **Language**: Python 3.12+
- **Database**: PostgreSQL 16 (Supabase)
- **ORM**: SQLAlchemy (async)
- **Migrations**: Alembic
- **Authentication**: Supabase Auth with JWT

## Prerequisites

- **Node.js** 20+
- **Python** 3.12+
- **Supabase Account** (free tier works)

## Getting Started

### 1. Supabase Setup

1. Create a new Supabase project at [supabase.com](https://supabase.com)
2. Note down your:
   - Project URL
   - Anon (public) key
   - Service role key
   - JWT secret (found in Project Settings → API)
   - Database connection string

3. In the Supabase SQL Editor, run the following to set up the database schema:

```sql
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create profiles table
CREATE TABLE public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create workspaces table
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

4. Disable email confirmation for development:
   - Go to Authentication → Settings
   - Under "Email Auth", disable "Confirm email"

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file from example
cp .env.example .env

# Edit .env with your Supabase credentials
# Required variables:
# - SUPABASE_URL
# - SUPABASE_KEY (anon key)
# - SUPABASE_SERVICE_KEY
# - SUPABASE_JWT_SECRET
# - DATABASE_URL

# Run database migrations
alembic upgrade head

# Start the backend server
uvicorn app.main:app --reload --port 8000
```

The backend API will be available at `http://localhost:8000`
- API documentation: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create .env.local file from example
cp .env.local.example .env.local

# Edit .env.local with your Supabase credentials
# Required variables:
# - NEXT_PUBLIC_SUPABASE_URL
# - NEXT_PUBLIC_SUPABASE_ANON_KEY
# - NEXT_PUBLIC_API_URL (default: http://localhost:8000)

# Start the development server
npm run dev
```

The frontend will be available at `http://localhost:3000`

## Environment Variables

### Backend (.env)

```bash
# App Configuration
APP_NAME="Prompt Workbench"
DEBUG=true
ENV=development

# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-role-key
SUPABASE_JWT_SECRET=your-jwt-secret

# Database
DATABASE_URL=postgresql://postgres:password@db.your-project.supabase.co:5432/postgres

# Sprint 3: Encryption Key for API Keys
# Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
ENCRYPTION_KEY=your-base64-fernet-key-here

# CORS
CORS_ORIGINS=["http://localhost:3000"]
```

#### Generating the Encryption Key

Sprint 3 requires an encryption key for securing LLM provider API keys. Generate one:

```bash
cd backend
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the output and add it to your `.env` file as `ENCRYPTION_KEY`.

### Frontend (.env.local)

```bash
# Supabase Configuration
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key

# Backend API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Project Structure

```
prompt-workbench/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/v1/         # API endpoints
│   │   ├── core/           # Config, security
│   │   ├── models/         # Pydantic models
│   │   ├── schemas/        # SQLAlchemy models
│   │   ├── services/       # Business logic
│   │   └── db/             # Database session
│   ├── tests/              # Backend tests
│   ├── alembic/            # Database migrations
│   └── requirements.txt
├── frontend/               # Next.js frontend
│   ├── app/
│   │   ├── (auth)/        # Auth pages
│   │   ├── (dashboard)/   # Protected pages
│   │   └── layout.tsx
│   ├── components/        # React components
│   │   └── ui/            # Shadcn components
│   ├── lib/
│   │   ├── api/           # API client
│   │   ├── hooks/         # Custom hooks
│   │   ├── stores/        # Zustand stores
│   │   └── supabase/      # Supabase client
│   └── package.json
├── .github/workflows/     # CI/CD
└── README.md
```

## Development

### Running Tests

**Backend Unit Tests:**
```bash
cd backend
pytest tests/unit/ -v
```

**Backend Integration Tests (Sprint 3):**
```bash
cd backend
pytest tests/integration/test_sprint3_e2e.py -v

# With coverage
pytest tests/integration/ --cov=app --cov-report=html
```

**Frontend E2E Tests (Playwright):**
```bash
cd frontend

# Install Playwright (first time only)
npx playwright install

# Run all E2E tests
npm run test:e2e

# Run with UI (interactive mode)
npm run test:e2e:ui

# Debug specific test
npx playwright test --debug -g "Full flow"
```

**Linting and Type Checking:**
```bash
cd frontend
npm run lint          # Run ESLint
npx tsc --noEmit     # Type check
```

### Database Migrations

**Create a new migration:**
```bash
cd backend
alembic revision --autogenerate -m "description"
```

**Apply migrations:**
```bash
alembic upgrade head
```

**Rollback migration:**
```bash
alembic downgrade -1
```

## API Endpoints

### Authentication

- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/logout` - Logout (requires auth)
- `GET /api/v1/auth/me` - Get current user (requires auth)

### Prompts (Sprint 2)

- `POST /api/v1/prompts` - Create prompt
- `GET /api/v1/prompts` - List prompts
- `GET /api/v1/prompts/{id}` - Get prompt by ID
- `PUT /api/v1/prompts/{id}` - Update prompt
- `DELETE /api/v1/prompts/{id}` - Delete prompt

### API Keys (Sprint 3)

- `POST /api/v1/api-keys` - Create encrypted API key
- `GET /api/v1/api-keys` - List API keys (masked)
- `GET /api/v1/api-keys/{id}` - Get API key
- `PATCH /api/v1/api-keys/{id}` - Update API key
- `DELETE /api/v1/api-keys/{id}` - Delete API key
- `POST /api/v1/api-keys/{id}/test` - Test API key connection

### Runs (Sprint 3)

- `POST /api/v1/runs/prompts/{prompt_id}/run` - Execute prompt (SSE streaming)
- `GET /api/v1/runs` - List run history
- `GET /api/v1/runs/{id}` - Get run details

### Health

- `GET /health` - Health check endpoint

Full API documentation with examples available at `http://localhost:8000/docs` when the backend is running.

## CI/CD

GitHub Actions workflow runs on pull requests to `main`:
- Backend: Runs pytest tests
- Frontend: Runs ESLint and TypeScript checks

## Sprint 3: Adding LLM Provider API Keys

After completing the setup, you'll need to add API keys for LLM providers:

1. **Start the application** (both frontend and backend)
2. **Login** to your account
3. **Navigate** to Settings → API Keys (`/settings/api-keys`)
4. **Click "Add API Key"** and fill in:
   - Provider (OpenAI, Anthropic, or Google)
   - Key name (e.g., "My OpenAI Key")
   - Your API key
   - Optionally set as default

5. **Test the connection** before saving
6. **Start using** prompts with variables!

### Where to Get API Keys

- **OpenAI**: https://platform.openai.com/api-keys
- **Anthropic**: https://console.anthropic.com/settings/keys
- **Google (Gemini)**: https://aistudio.google.com/app/apikey

## Troubleshooting

### Backend Issues

**Database connection fails:**
- Verify DATABASE_URL is correct
- Check that Supabase project is active
- Ensure you're using the connection string with the password

**JWT verification fails:**
- Verify SUPABASE_JWT_SECRET matches your project's JWT secret
- Check that the JWT secret is from Project Settings → API

**Missing ENCRYPTION_KEY error:**
- Generate encryption key: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
- Add to `.env` as `ENCRYPTION_KEY=<generated-key>`
- Restart backend server

**Alembic migration fails:**
- Ensure you're in the backend directory
- Activate virtual environment first
- Check DATABASE_URL is correct
- Try: `alembic current` to see current state

### Frontend Issues

**Supabase auth not working:**
- Verify NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY
- Check browser console for errors
- Ensure email confirmation is disabled in Supabase settings

**API requests failing:**
- Verify backend is running on port 8000
- Check NEXT_PUBLIC_API_URL is correct
- Look at browser Network tab for error details

**Streaming not working:**
- Check browser console for EventSource errors
- Verify CORS settings allow your frontend origin
- Ensure API key is valid and tested

### Sprint 3 Specific Issues

**API key encryption fails:**
- Verify ENCRYPTION_KEY is a valid Fernet key (44 characters, base64-encoded)
- Don't use quotes around the key in .env
- Regenerate if corrupted

**LLM provider errors:**
- **401 Unauthorized**: API key is invalid or expired
- **429 Rate Limit**: Too many requests, wait or upgrade plan
- **500 Server Error**: Check provider status page
- Test connection in Settings → API Keys

**Variables not detected:**
- Use `{{variable_name}}` syntax (double curly braces)
- Variable names: letters, numbers, underscores, hyphens only
- No spaces inside braces: `{{name}}` not `{{ name }}`

**Streaming stops mid-response:**
- Check browser console for errors
- Verify API key has sufficient quota
- Check network connection stability
- Look at backend logs for errors

## Next Steps (Sprint 4)

Planned features for future sprints:
- Flow builder (chain multiple prompts)
- A/B testing framework
- Prompt versioning and diff
- Team collaboration features
- Advanced analytics dashboard

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests and linting
4. Submit a pull request

## License

[Your License Here]

## Support

For issues and questions, please create an issue in this repository.
