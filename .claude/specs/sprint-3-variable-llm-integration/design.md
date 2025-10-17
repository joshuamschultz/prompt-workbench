# Design Document
# Sprint 3: Variable System & LLM Integration

**Version:** 1.0
**Last Updated:** October 16, 2025
**Status:** Ready for Implementation
**Sprint Theme:** Make prompts dynamic and executable

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Components and Interfaces](#components-and-interfaces)
4. [Data Models](#data-models)
5. [API Design](#api-design)
6. [LLM Provider Integration](#llm-provider-integration)
7. [Security Architecture](#security-architecture)
8. [Frontend Design](#frontend-design)
9. [Error Handling](#error-handling)
10. [Testing Strategy](#testing-strategy)
11. [Performance Considerations](#performance-considerations)
12. [Deployment](#deployment)

---

## Overview

### Feature Summary

Sprint 3 transforms static prompts into dynamic, executable templates by implementing:

1. **Template Service**: Parse and inject `{{variables}}` into prompt content
2. **Multi-LLM Integration**: Support for OpenAI, Anthropic, and Google Gemini
3. **API Key Management**: Secure storage and retrieval of provider API keys
4. **Streaming Execution**: Real-time response streaming via Server-Sent Events (SSE)
5. **Run History**: Persistent storage of execution metadata and results
6. **Frontend Components**: Auto-generated variable forms and streaming response UI

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Server-Sent Events (SSE) for streaming** | Simpler than WebSocket, works with HTTP/1.1, browser-native EventSource API |
| **AES-256 encryption for API keys** | Industry standard, supported by Python cryptography library |
| **Provider Factory Pattern** | Easily extensible to new providers, consistent interface |
| **Workspace-scoped API keys** | Supports team collaboration, one key per provider per workspace |
| **Separate run execution endpoint** | Cleaner separation of concerns, easier to add flow execution later |
| **React Query for data fetching** | Automatic caching, loading states, error handling |

### System Boundaries

**In Scope:**
- Variable parsing and injection
- Direct LLM provider integration (OpenAI, Anthropic, Google)
- API key CRUD and encryption
- Streaming prompt execution
- Run history storage and retrieval
- Frontend variable forms and streaming UI

**Out of Scope:**
- Flow execution (Sprint 5+)
- Model selection UI (moved to workflow level)
- Batch/bulk processing
- Custom model fine-tuning
- Image/audio models
- Cost budgeting and alerts

---

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend - Next.js"
        UI[User Interface]
        VF[Variable Form]
        SO[Streaming Output]
        API_CLIENT[API Client]
    end

    subgraph "Backend - FastAPI"
        AUTH[Auth Middleware]
        PROMPT_API[Prompts API]
        RUN_API[Run API]
        KEY_API[API Keys API]

        TEMPLATE_SVC[Template Service]
        LLM_SVC[LLM Service]
        KEY_SVC[API Key Service]

        PROVIDER_FACTORY[Provider Factory]
        OPENAI[OpenAI Provider]
        ANTHROPIC[Anthropic Provider]
        GOOGLE[Google Provider]
    end

    subgraph "Data Layer"
        DB[(PostgreSQL)]
        CACHE[(Redis - Optional)]
    end

    subgraph "External Services"
        OPENAI_API[OpenAI API]
        ANTHROPIC_API[Anthropic API]
        GOOGLE_API[Google Gemini API]
    end

    UI --> VF
    VF --> API_CLIENT
    API_CLIENT --> RUN_API

    RUN_API --> AUTH
    AUTH --> TEMPLATE_SVC
    TEMPLATE_SVC --> LLM_SVC
    LLM_SVC --> KEY_SVC
    KEY_SVC --> DB

    LLM_SVC --> PROVIDER_FACTORY
    PROVIDER_FACTORY --> OPENAI
    PROVIDER_FACTORY --> ANTHROPIC
    PROVIDER_FACTORY --> GOOGLE

    OPENAI --> OPENAI_API
    ANTHROPIC --> ANTHROPIC_API
    GOOGLE --> GOOGLE_API

    API_CLIENT --> SO
    RUN_API --> DB
```

### Data Flow: Prompt Execution

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Template
    participant KeySvc
    participant LLM
    participant Provider
    participant DB

    User->>Frontend: Fill variable form & submit
    Frontend->>API: POST /api/v1/prompts/{id}/run
    API->>API: Authenticate user
    API->>DB: Fetch prompt by ID
    DB-->>API: Prompt content & metadata
    API->>Template: Inject variables
    Template-->>API: Final prompt text
    API->>KeySvc: Get API key for provider
    KeySvc->>DB: Fetch encrypted key
    DB-->>KeySvc: Encrypted key
    KeySvc-->>API: Decrypted key
    API->>DB: Create run record (status: running)
    API->>LLM: Stream generate(prompt, provider, model)
    LLM->>Provider: Initialize provider client
    Provider->>Provider: External API call (streaming)

    loop Stream chunks
        Provider-->>LLM: Text chunk
        LLM-->>API: Chunk
        API-->>Frontend: SSE event: chunk
        Frontend->>User: Display chunk
    end

    Provider-->>LLM: Final metadata (tokens, cost)
    LLM-->>API: Complete response
    API->>DB: Update run record (status: completed)
    API-->>Frontend: SSE event: end
    Frontend->>User: Show completion + metadata
```

### Component Relationships

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend Layer                        │
├─────────────────────────────────────────────────────────────┤
│  PromptEditor    VariableForm    StreamOutput    RunHistory │
│       │               │                │              │      │
│       └───────────────┴────────────────┴──────────────┘      │
│                         │                                    │
│                    API Client                                │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│                      API Layer (FastAPI)                     │
├─────────────────────────────────────────────────────────────┤
│  AuthMiddleware  →  PromptRouter  →  RunRouter  →  KeyRouter│
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│                      Service Layer                           │
├─────────────────────────────────────────────────────────────┤
│  TemplateService  ─→  LLMService  ─→  APIKeyService         │
│                         │                                    │
│                    ProviderFactory                           │
│                         │                                    │
│          ┌──────────────┼──────────────┐                    │
│          │              │               │                    │
│   OpenAIProvider  AnthropicProvider  GoogleProvider         │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│                      Data Layer                              │
├─────────────────────────────────────────────────────────────┤
│  PromptCRUD    RunCRUD    APIKeyCRUD    SQLAlchemy ORM      │
└──────────────────────────┬──────────────────────────────────┘
                           │
                     PostgreSQL
```

---

## Components and Interfaces

### Backend Components

#### 1. Template Service

**Responsibility:** Parse and inject variables into prompt templates.

**Interface:**

```python
class TemplateService:
    def extract_variables(self, content: str) -> List[str]:
        """Extract all unique variables from content."""
        pass

    def inject_variables(
        self,
        content: str,
        variables: Dict[str, Any]
    ) -> str:
        """Inject variable values into template."""
        pass

    def validate_variables(
        self,
        content: str,
        variables: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Validate all required variables are provided.
        Returns (is_valid, missing_vars)
        """
        pass
```

**Implementation Details:**

- Uses regex pattern: `\{\{([a-zA-Z0-9_-]+)\}\}`
- Variable names: alphanumeric, underscore, hyphen
- Whitespace inside `{{ var }}` is trimmed
- Case-sensitive variable matching
- Multiple occurrences of same variable all replaced

**File:** `backend/app/services/template_service.py`

---

#### 2. LLM Service

**Responsibility:** Orchestrate LLM provider calls with streaming support.

**Interface:**

```python
from typing import AsyncGenerator, Dict, Any
from enum import Enum

class ModelProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"

class LLMService:
    def __init__(self, provider_factory: ProviderFactory):
        self.provider_factory = provider_factory

    async def generate_stream(
        self,
        provider: ModelProvider,
        model: str,
        api_key: str,
        prompt: str,
        **kwargs
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream generated text from LLM provider.

        Yields:
            dict: Event data with structure:
                {
                    "type": "start" | "chunk" | "end" | "error",
                    "content": str (for chunks),
                    "metadata": dict (for end event)
                }
        """
        pass

    def calculate_cost(
        self,
        provider: ModelProvider,
        model: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> float:
        """Calculate cost in USD based on token usage."""
        pass
```

**File:** `backend/app/services/llm_service.py`

---

#### 3. Provider Factory

**Responsibility:** Create provider-specific clients.

**Interface:**

```python
from abc import ABC, abstractmethod

class BaseProvider(ABC):
    """Base class for all LLM providers."""

    @abstractmethod
    async def stream_completion(
        self,
        prompt: str,
        model: str,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Stream completion text chunks."""
        pass

    @abstractmethod
    def get_token_count(
        self,
        text: str,
        model: str
    ) -> int:
        """Get token count for text."""
        pass

class ProviderFactory:
    def create_provider(
        self,
        provider: ModelProvider,
        api_key: str
    ) -> BaseProvider:
        """Factory method to create provider instance."""
        if provider == ModelProvider.OPENAI:
            return OpenAIProvider(api_key)
        elif provider == ModelProvider.ANTHROPIC:
            return AnthropicProvider(api_key)
        elif provider == ModelProvider.GOOGLE:
            return GoogleProvider(api_key)
        else:
            raise ValueError(f"Unknown provider: {provider}")
```

**File:** `backend/app/services/provider_factory.py`

---

#### 4. OpenAI Provider

**Implementation:**

```python
import openai
from typing import AsyncGenerator

class OpenAIProvider(BaseProvider):
    MODELS = {
        "gpt-4": {"input": 0.03, "output": 0.06},  # per 1K tokens
        "gpt-4-turbo": {"input": 0.01, "output": 0.03},
        "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    }

    def __init__(self, api_key: str):
        self.client = openai.AsyncOpenAI(api_key=api_key)

    async def stream_completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096
    ) -> AsyncGenerator[str, None]:
        stream = await self.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    def get_token_count(self, text: str, model: str) -> int:
        # Use tiktoken for accurate count
        import tiktoken
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
```

**File:** `backend/app/services/providers/openai_provider.py`

---

#### 5. Anthropic Provider

**Implementation:**

```python
import anthropic
from typing import AsyncGenerator

class AnthropicProvider(BaseProvider):
    MODELS = {
        "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
        "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.015},
        "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
    }

    def __init__(self, api_key: str):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)

    async def stream_completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 1.0,
        max_tokens: int = 4096
    ) -> AsyncGenerator[str, None]:
        async with self.client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}]
        ) as stream:
            async for text in stream.text_stream:
                yield text

    def get_token_count(self, text: str, model: str) -> int:
        # Anthropic uses same tokenizer as OpenAI (approximate)
        # For exact count, use: self.client.count_tokens(text)
        return len(text) // 4  # Rough estimate
```

**File:** `backend/app/services/providers/anthropic_provider.py`

---

#### 6. Google Provider

**Implementation:**

```python
import google.generativeai as genai
from typing import AsyncGenerator

class GoogleProvider(BaseProvider):
    MODELS = {
        "gemini-pro": {"input": 0.00025, "output": 0.0005},
        "gemini-pro-vision": {"input": 0.00025, "output": 0.0005},
    }

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)

    async def stream_completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.9,
        max_tokens: int = 8192
    ) -> AsyncGenerator[str, None]:
        model_instance = genai.GenerativeModel(model)

        response = await model_instance.generate_content_async(
            prompt,
            stream=True,
            generation_config=genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens
            )
        )

        async for chunk in response:
            if chunk.text:
                yield chunk.text

    def get_token_count(self, text: str, model: str) -> int:
        # Google uses different tokenization
        # Approximate: 1 token ≈ 4 characters
        return len(text) // 4
```

**File:** `backend/app/services/providers/google_provider.py`

---

#### 7. API Key Service

**Responsibility:** Encrypt, decrypt, and manage API keys.

**Interface:**

```python
from cryptography.fernet import Fernet

class APIKeyService:
    def __init__(self, encryption_key: bytes):
        self.cipher = Fernet(encryption_key)

    def encrypt(self, api_key: str) -> str:
        """Encrypt API key for storage."""
        encrypted = self.cipher.encrypt(api_key.encode())
        return encrypted.decode()

    def decrypt(self, encrypted_key: str) -> str:
        """Decrypt API key for use."""
        decrypted = self.cipher.decrypt(encrypted_key.encode())
        return decrypted.decode()

    def test_connection(
        self,
        provider: ModelProvider,
        api_key: str
    ) -> bool:
        """Test if API key is valid by making minimal API call."""
        try:
            provider_client = ProviderFactory().create_provider(
                provider,
                api_key
            )
            # Make minimal test call (e.g., list models)
            # Implementation varies by provider
            return True
        except Exception:
            return False
```

**Configuration:**

```python
# backend/app/core/config.py
class Settings(BaseSettings):
    # ...existing settings...

    # Encryption
    ENCRYPTION_KEY: str  # Base64-encoded Fernet key

    @property
    def encryption_key_bytes(self) -> bytes:
        import base64
        return base64.b64decode(self.ENCRYPTION_KEY)
```

**Generate encryption key:**

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**File:** `backend/app/services/api_key_service.py`

---

### Frontend Components

#### 1. Variable Form Component

**Responsibility:** Auto-generate form inputs for detected variables.

**Props:**

```typescript
interface VariableFormProps {
  promptId: string
  promptContent: string
  onSubmit: (values: Record<string, string>) => void
  onCancel: () => void
  previousValues?: Record<string, string>
}
```

**File:** `frontend/components/prompts/variable-form.tsx`

**Implementation:**

```typescript
export function VariableForm({
  promptContent,
  onSubmit,
  previousValues
}: VariableFormProps) {
  const variables = extractVariables(promptContent)
  const [values, setValues] = useState<Record<string, string>>(
    previousValues || {}
  )

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    // Validate all variables have values
    const missingVars = variables.filter(v => !values[v]?.trim())
    if (missingVars.length > 0) {
      toast.error(`Please provide values for: ${missingVars.join(', ')}`)
      return
    }

    onSubmit(values)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {variables.map(varName => (
        <div key={varName}>
          <Label htmlFor={varName}>
            {formatVariableName(varName)}
            <span className="text-red-500">*</span>
          </Label>
          <Textarea
            id={varName}
            value={values[varName] || ''}
            onChange={(e) => setValues({
              ...values,
              [varName]: e.target.value
            })}
            placeholder={`Enter ${varName}...`}
            required
          />
        </div>
      ))}

      <div className="flex gap-2 justify-end">
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit">
          Run Prompt
        </Button>
      </div>
    </form>
  )
}
```

---

#### 2. Streaming Output Component

**Responsibility:** Display streaming LLM responses in real-time.

**Props:**

```typescript
interface StreamingOutputProps {
  promptId: string
  provider: string
  model: string
  variables: Record<string, string>
}
```

**File:** `frontend/components/prompts/streaming-output.tsx`

**Implementation:**

```typescript
export function StreamingOutput({
  promptId,
  provider,
  model,
  variables
}: StreamingOutputProps) {
  const [output, setOutput] = useState('')
  const [status, setStatus] = useState<'connecting' | 'streaming' | 'completed' | 'error'>('connecting')
  const [metadata, setMetadata] = useState<any>(null)
  const outputRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const eventSource = new EventSource(
      `/api/v1/prompts/${promptId}/run?` +
      new URLSearchParams({
        provider,
        model,
        ...variables
      })
    )

    eventSource.addEventListener('start', () => {
      setStatus('streaming')
    })

    eventSource.addEventListener('chunk', (e) => {
      const data = JSON.parse(e.data)
      setOutput(prev => prev + data.content)

      // Auto-scroll to bottom
      if (outputRef.current) {
        outputRef.current.scrollTop = outputRef.current.scrollHeight
      }
    })

    eventSource.addEventListener('end', (e) => {
      const data = JSON.parse(e.data)
      setMetadata(data.metadata)
      setStatus('completed')
      eventSource.close()
    })

    eventSource.addEventListener('error', (e) => {
      const data = JSON.parse(e.data)
      setStatus('error')
      toast.error(data.message)
      eventSource.close()
    })

    return () => eventSource.close()
  }, [promptId, provider, model, variables])

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <Badge variant={status === 'completed' ? 'success' : 'default'}>
          {status === 'connecting' && 'Connecting...'}
          {status === 'streaming' && 'Generating...'}
          {status === 'completed' && 'Completed'}
          {status === 'error' && 'Error'}
        </Badge>

        {metadata && (
          <div className="text-sm text-gray-500">
            {metadata.tokens_used} tokens •
            ${metadata.cost.toFixed(4)} •
            {metadata.duration_ms}ms
          </div>
        )}
      </div>

      <div
        ref={outputRef}
        className="bg-gray-50 p-4 rounded-lg min-h-[300px] max-h-[600px] overflow-y-auto"
      >
        <ReactMarkdown>{output}</ReactMarkdown>
      </div>

      {status === 'completed' && (
        <div className="flex gap-2">
          <Button onClick={() => navigator.clipboard.writeText(output)}>
            Copy
          </Button>
          <Button variant="outline" onClick={() => window.location.reload()}>
            Run Again
          </Button>
        </div>
      )}
    </div>
  )
}
```

---

#### 3. API Key Settings Component

**File:** `frontend/app/(dashboard)/settings/api-keys/page.tsx`

**Features:**

- List API keys grouped by provider
- Add new API key with test connection
- Delete API key with confirmation
- Masked key display: `sk-***************abc`
- Connection status indicator

---

## Data Models

### Database Schema

#### 1. API Keys Table

```sql
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    provider TEXT NOT NULL CHECK (provider IN ('openai', 'anthropic', 'google')),
    name TEXT NOT NULL,
    encrypted_key TEXT NOT NULL,
    is_default BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    last_tested_at TIMESTAMPTZ,
    connection_status TEXT CHECK (connection_status IN ('active', 'error', 'untested')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(workspace_id, provider, is_default) WHERE is_default = TRUE,
    CONSTRAINT one_default_per_provider CHECK (
        NOT is_default OR
        NOT EXISTS (
            SELECT 1 FROM api_keys ak2
            WHERE ak2.workspace_id = api_keys.workspace_id
            AND ak2.provider = api_keys.provider
            AND ak2.is_default = TRUE
            AND ak2.id != api_keys.id
        )
    )
);

CREATE INDEX idx_api_keys_workspace_provider ON api_keys(workspace_id, provider);
```

#### 2. Runs Table

```sql
CREATE TABLE runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    prompt_id UUID REFERENCES prompts(id) ON DELETE SET NULL,
    flow_id UUID REFERENCES flows(id) ON DELETE SET NULL,
    user_id UUID NOT NULL,  -- References auth.users(id)

    -- Execution config
    provider TEXT NOT NULL,
    model TEXT NOT NULL,

    -- Inputs/Outputs
    variables JSONB NOT NULL,
    prompt_text TEXT NOT NULL,  -- Final prompt after variable injection
    response_text TEXT,

    -- Metadata
    status TEXT DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed')),
    error_message TEXT,
    error_type TEXT,

    -- Usage tracking
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_tokens INTEGER,
    cost_usd DECIMAL(10, 6),

    -- Timing
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    duration_ms INTEGER,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    CHECK (prompt_id IS NOT NULL OR flow_id IS NOT NULL)
);

CREATE INDEX idx_runs_workspace ON runs(workspace_id);
CREATE INDEX idx_runs_prompt ON runs(prompt_id);
CREATE INDEX idx_runs_status ON runs(status);
CREATE INDEX idx_runs_created ON runs(created_at DESC);
```

### Pydantic Models

#### Run Models

**File:** `backend/app/models/run.py`

```python
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from enum import Enum

class RunStatus(str, Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class RunCreate(BaseModel):
    """Request to create a run execution."""
    provider: str = Field(..., description="LLM provider (openai, anthropic, google)")
    model: str = Field(..., description="Model name")
    variables: Dict[str, str] = Field(..., description="Variable values")

class RunResponse(BaseModel):
    """Run execution response."""
    id: UUID
    prompt_id: Optional[UUID]
    flow_id: Optional[UUID]
    provider: str
    model: str
    variables: Dict[str, str]
    prompt_text: str
    response_text: Optional[str]
    status: RunStatus
    error_message: Optional[str]
    prompt_tokens: Optional[int]
    completion_tokens: Optional[int]
    total_tokens: Optional[int]
    cost_usd: Optional[float]
    duration_ms: Optional[int]
    started_at: datetime
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}
```

#### API Key Models

**File:** `backend/app/models/api_key.py`

```python
from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime

class APIKeyCreate(BaseModel):
    """Request to create an API key."""
    provider: str = Field(..., description="Provider (openai, anthropic, google)")
    name: str = Field(..., description="Key name")
    api_key: str = Field(..., description="The actual API key")
    is_default: bool = Field(default=False, description="Set as default for provider")

class APIKeyUpdate(BaseModel):
    """Request to update an API key."""
    name: Optional[str] = None
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None

class APIKeyResponse(BaseModel):
    """API key response (key is masked)."""
    id: UUID
    workspace_id: UUID
    provider: str
    name: str
    masked_key: str  # e.g., "sk-***************abc"
    is_default: bool
    is_active: bool
    connection_status: Optional[str]
    last_tested_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}
```

---

## API Design

### Run Execution Endpoint

**Endpoint:** `POST /api/v1/prompts/{prompt_id}/run`

**Request:**

```json
{
  "provider": "openai",
  "model": "gpt-4",
  "variables": {
    "topic": "AI in healthcare",
    "tone": "professional"
  }
}
```

**Response:** Server-Sent Events (SSE) stream

**SSE Event Types:**

1. **start** - Execution started

```
event: start
data: {"run_id": "123e4567-e89b-12d3-a456-426614174000"}
```

2. **chunk** - Text chunk received

```
event: chunk
data: {"content": "The future of AI in healthcare..."}
```

3. **end** - Execution completed

```
event: end
data: {
  "run_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "completed",
  "metadata": {
    "prompt_tokens": 150,
    "completion_tokens": 300,
    "total_tokens": 450,
    "cost_usd": 0.0135,
    "duration_ms": 2340
  }
}
```

4. **error** - Execution failed

```
event: error
data: {
  "error_type": "rate_limit",
  "message": "Rate limit exceeded. Please try again in 60 seconds."
}
```

**Implementation:**

```python
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import json
import asyncio

router = APIRouter()

@router.post("/prompts/{prompt_id}/run")
async def run_prompt(
    prompt_id: UUID,
    run_request: RunCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    template_svc: TemplateService = Depends(get_template_service),
    llm_svc: LLMService = Depends(get_llm_service),
    key_svc: APIKeyService = Depends(get_api_key_service)
):
    # 1. Fetch prompt
    prompt = await crud.prompt.get(db, prompt_id, current_user["workspace_id"])
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")

    # 2. Validate variables
    is_valid, missing = template_svc.validate_variables(
        prompt.content,
        run_request.variables
    )
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=f"Missing variables: {', '.join(missing)}"
        )

    # 3. Inject variables
    final_prompt = template_svc.inject_variables(
        prompt.content,
        run_request.variables
    )

    # 4. Get API key
    api_key_record = await crud.api_key.get_default(
        db,
        current_user["workspace_id"],
        run_request.provider
    )
    if not api_key_record:
        raise HTTPException(
            status_code=400,
            detail=f"No API key configured for {run_request.provider}"
        )

    api_key = key_svc.decrypt(api_key_record.encrypted_key)

    # 5. Create run record
    run = await crud.run.create(
        db,
        workspace_id=current_user["workspace_id"],
        prompt_id=prompt_id,
        user_id=current_user["user_id"],
        provider=run_request.provider,
        model=run_request.model,
        variables=run_request.variables,
        prompt_text=final_prompt,
        status=RunStatus.RUNNING
    )

    # 6. Stream response
    async def stream_generator():
        try:
            # Send start event
            yield f"event: start\ndata: {json.dumps({'run_id': str(run.id)})}\n\n"

            full_response = ""
            start_time = asyncio.get_event_loop().time()

            # Stream chunks
            async for event in llm_svc.generate_stream(
                run_request.provider,
                run_request.model,
                api_key,
                final_prompt
            ):
                if event["type"] == "chunk":
                    full_response += event["content"]
                    yield f"event: chunk\ndata: {json.dumps(event)}\n\n"

            # Calculate duration
            duration_ms = int((asyncio.get_event_loop().time() - start_time) * 1000)

            # Get token count and cost
            prompt_tokens = llm_svc.get_token_count(final_prompt, run_request.model)
            completion_tokens = llm_svc.get_token_count(full_response, run_request.model)
            total_tokens = prompt_tokens + completion_tokens
            cost_usd = llm_svc.calculate_cost(
                run_request.provider,
                run_request.model,
                prompt_tokens,
                completion_tokens
            )

            # Update run record
            await crud.run.update(
                db,
                run.id,
                response_text=full_response,
                status=RunStatus.COMPLETED,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost_usd=cost_usd,
                duration_ms=duration_ms,
                completed_at=datetime.utcnow()
            )

            # Send end event
            yield f"event: end\ndata: {json.dumps({
                'run_id': str(run.id),
                'status': 'completed',
                'metadata': {
                    'prompt_tokens': prompt_tokens,
                    'completion_tokens': completion_tokens,
                    'total_tokens': total_tokens,
                    'cost_usd': cost_usd,
                    'duration_ms': duration_ms
                }
            })}\n\n"

        except Exception as e:
            # Update run as failed
            await crud.run.update(
                db,
                run.id,
                status=RunStatus.FAILED,
                error_message=str(e),
                error_type=type(e).__name__,
                completed_at=datetime.utcnow()
            )

            # Send error event
            yield f"event: error\ndata: {json.dumps({
                'error_type': type(e).__name__,
                'message': str(e)
            })}\n\n"

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable buffering for nginx
        }
    )
```

---

### API Key Endpoints

#### Create API Key

**Endpoint:** `POST /api/v1/api-keys`

**Request:**

```json
{
  "provider": "openai",
  "name": "My OpenAI Key",
  "api_key": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "is_default": true
}
```

**Response:**

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "workspace_id": "workspace-uuid",
  "provider": "openai",
  "name": "My OpenAI Key",
  "masked_key": "sk-***************************xxxx",
  "is_default": true,
  "is_active": true,
  "connection_status": "untested",
  "created_at": "2025-10-16T10:30:00Z"
}
```

#### List API Keys

**Endpoint:** `GET /api/v1/api-keys`

**Response:**

```json
{
  "api_keys": [
    {
      "id": "...",
      "provider": "openai",
      "name": "My OpenAI Key",
      "masked_key": "sk-***************************xxxx",
      "is_default": true,
      "connection_status": "active",
      "last_tested_at": "2025-10-16T10:30:00Z"
    }
  ]
}
```

#### Test API Key Connection

**Endpoint:** `POST /api/v1/api-keys/{key_id}/test`

**Response:**

```json
{
  "success": true,
  "message": "Connection successful"
}
```

Or:

```json
{
  "success": false,
  "message": "Invalid API key"
}
```

---

## LLM Provider Integration

### Supported Models

| Provider | Model | Context Window | Input Cost (per 1K tokens) | Output Cost (per 1K tokens) |
|----------|-------|----------------|----------------------------|----------------------------|
| **OpenAI** | gpt-4 | 8K | $0.03 | $0.06 |
| | gpt-4-turbo | 128K | $0.01 | $0.03 |
| | gpt-3.5-turbo | 16K | $0.0005 | $0.0015 |
| **Anthropic** | claude-3-opus | 200K | $0.015 | $0.075 |
| | claude-3-5-sonnet | 200K | $0.003 | $0.015 |
| | claude-3-haiku | 200K | $0.00025 | $0.00125 |
| **Google** | gemini-pro | 32K | $0.00025 | $0.0005 |
| | gemini-pro-vision | 32K | $0.00025 | $0.0005 |

### Provider Configuration

**File:** `backend/app/services/provider_config.py`

```python
from typing import Dict, Any

PROVIDER_CONFIG: Dict[str, Dict[str, Any]] = {
    "openai": {
        "models": {
            "gpt-4": {
                "context_window": 8192,
                "pricing": {"input": 0.03, "output": 0.06}
            },
            "gpt-4-turbo": {
                "context_window": 128000,
                "pricing": {"input": 0.01, "output": 0.03}
            },
            "gpt-3.5-turbo": {
                "context_window": 16384,
                "pricing": {"input": 0.0005, "output": 0.0015}
            }
        },
        "timeout": 30,
        "max_retries": 3
    },
    "anthropic": {
        "models": {
            "claude-3-opus-20240229": {
                "context_window": 200000,
                "pricing": {"input": 0.015, "output": 0.075}
            },
            "claude-3-5-sonnet-20241022": {
                "context_window": 200000,
                "pricing": {"input": 0.003, "output": 0.015}
            },
            "claude-3-haiku-20240307": {
                "context_window": 200000,
                "pricing": {"input": 0.00025, "output": 0.00125}
            }
        },
        "timeout": 30,
        "max_retries": 3
    },
    "google": {
        "models": {
            "gemini-pro": {
                "context_window": 32768,
                "pricing": {"input": 0.00025, "output": 0.0005}
            },
            "gemini-pro-vision": {
                "context_window": 32768,
                "pricing": {"input": 0.00025, "output": 0.0005}
            }
        },
        "timeout": 30,
        "max_retries": 3
    }
}
```

---

## Security Architecture

### API Key Encryption

**Encryption Flow:**

```
User Input (API Key)
    ↓
AES-256 Encryption (Fernet)
    ↓
Base64 Encoded Ciphertext
    ↓
Store in PostgreSQL
```

**Decryption Flow:**

```
Fetch from PostgreSQL
    ↓
Base64 Decode
    ↓
AES-256 Decryption (Fernet)
    ↓
Plain API Key (in memory only)
    ↓
Use for LLM API Call
    ↓
Discard (never logged)
```

**Key Management:**

- Encryption key stored in environment variable: `ENCRYPTION_KEY`
- Never hardcoded or committed to git
- Rotated periodically (requires re-encryption of all keys)

**Implementation:**

```python
from cryptography.fernet import Fernet
import base64

class APIKeyService:
    def __init__(self, encryption_key: str):
        # encryption_key is base64-encoded Fernet key
        self.cipher = Fernet(encryption_key.encode())

    def encrypt(self, api_key: str) -> str:
        encrypted = self.cipher.encrypt(api_key.encode())
        return encrypted.decode()

    def decrypt(self, encrypted_key: str) -> str:
        decrypted = self.cipher.decrypt(encrypted_key.encode())
        return decrypted.decode()
```

### Access Control

**Workspace-Level Isolation:**

- All API keys are scoped to workspace
- Users can only access keys in their workspace
- Row-Level Security (RLS) enforced in PostgreSQL

**RLS Policy:**

```sql
CREATE POLICY "Users can manage workspace api_keys"
  ON api_keys FOR ALL
  USING (workspace_id IN (
    SELECT id FROM workspaces WHERE user_id = auth.uid()
  ));
```

### Secure Logging

**Never Log:**

- Raw API keys (encrypted or decrypted)
- LLM responses containing sensitive data
- User variable values

**Always Log:**

- API call metadata (provider, model, timestamp)
- Error messages (sanitized)
- Performance metrics

---

## Error Handling

### Error Classification

```python
class ErrorType(str, Enum):
    RATE_LIMIT = "rate_limit"
    INVALID_API_KEY = "invalid_api_key"
    NETWORK_ERROR = "network_error"
    TIMEOUT = "timeout"
    INVALID_REQUEST = "invalid_request"
    PROVIDER_ERROR = "provider_error"
    UNKNOWN = "unknown"
```

### Retry Strategy

| Error Type | Retryable | Max Retries | Backoff |
|------------|-----------|-------------|---------|
| Rate Limit (429) | Yes | 3 | Exponential (1s, 2s, 4s) |
| Network Error | Yes | 3 | Exponential |
| Timeout | No | 0 | N/A |
| Invalid API Key | No | 0 | N/A |
| Invalid Request (400) | No | 0 | N/A |

**Implementation:**

```python
import asyncio
from typing import Optional

async def retry_with_backoff(
    func,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    error_types: tuple = (Exception,)
) -> Any:
    """Retry function with exponential backoff."""
    delay = initial_delay

    for attempt in range(max_retries):
        try:
            return await func()
        except error_types as e:
            if attempt == max_retries - 1:
                raise

            await asyncio.sleep(delay)
            delay *= 2  # Exponential backoff

    raise Exception("Max retries exceeded")
```

### User-Facing Error Messages

```python
ERROR_MESSAGES = {
    ErrorType.RATE_LIMIT: "Rate limit exceeded. Please try again in a few minutes.",
    ErrorType.INVALID_API_KEY: "Invalid API key. Please check your settings.",
    ErrorType.NETWORK_ERROR: "Network error. Please check your connection and try again.",
    ErrorType.TIMEOUT: "Request timed out. Try a shorter prompt or different model.",
    ErrorType.INVALID_REQUEST: "Invalid request. Please check your prompt and try again.",
    ErrorType.PROVIDER_ERROR: "Provider error. The LLM service is experiencing issues.",
    ErrorType.UNKNOWN: "An unexpected error occurred. Please try again."
}
```

---

## Testing Strategy

### Unit Tests

**Template Service Tests:**

```python
# backend/tests/test_template_service.py
import pytest
from app.services.template_service import TemplateService

def test_extract_variables():
    svc = TemplateService()
    content = "Hello {{name}}, you are {{age}} years old. Your name is {{name}}."
    variables = svc.extract_variables(content)

    assert variables == ["age", "name"]  # Sorted, unique

def test_inject_variables():
    svc = TemplateService()
    content = "Hello {{name}}, you are {{age}} years old."
    variables = {"name": "Alice", "age": "25"}

    result = svc.inject_variables(content, variables)

    assert result == "Hello Alice, you are 25 years old."

def test_validate_variables_missing():
    svc = TemplateService()
    content = "Hello {{name}}, you are {{age}} years old."
    variables = {"name": "Alice"}  # Missing "age"

    is_valid, missing = svc.validate_variables(content, variables)

    assert not is_valid
    assert missing == ["age"]
```

**Provider Tests:**

```python
# backend/tests/test_providers.py
import pytest
from app.services.providers.openai_provider import OpenAIProvider

@pytest.mark.asyncio
async def test_openai_stream(mock_openai_client):
    provider = OpenAIProvider(api_key="test-key")
    provider.client = mock_openai_client

    chunks = []
    async for chunk in provider.stream_completion("Hello", "gpt-3.5-turbo"):
        chunks.append(chunk)

    assert len(chunks) > 0
    assert "".join(chunks) == "Hello, world!"
```

### Integration Tests

**Run Execution Test:**

```python
# backend/tests/test_run_execution.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_run_prompt_success(async_client: AsyncClient, test_user, test_prompt):
    # Create API key
    await async_client.post(
        "/api/v1/api-keys",
        json={
            "provider": "openai",
            "name": "Test Key",
            "api_key": "sk-test",
            "is_default": True
        },
        headers={"Authorization": f"Bearer {test_user.token}"}
    )

    # Run prompt
    response = await async_client.post(
        f"/api/v1/prompts/{test_prompt.id}/run",
        json={
            "provider": "openai",
            "model": "gpt-3.5-turbo",
            "variables": {"name": "Alice"}
        },
        headers={"Authorization": f"Bearer {test_user.token}"}
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/event-stream"
```

### Frontend Tests

**Variable Form Test:**

```typescript
// frontend/components/prompts/__tests__/variable-form.test.tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { VariableForm } from '../variable-form'

test('renders form with detected variables', () => {
  const content = "Hello {{name}}, you are {{age}} years old."
  const onSubmit = jest.fn()

  render(<VariableForm promptContent={content} onSubmit={onSubmit} />)

  expect(screen.getByLabelText('Name')).toBeInTheDocument()
  expect(screen.getByLabelText('Age')).toBeInTheDocument()
})

test('validates required fields', () => {
  const content = "Hello {{name}}"
  const onSubmit = jest.fn()

  render(<VariableForm promptContent={content} onSubmit={onSubmit} />)

  fireEvent.click(screen.getByText('Run Prompt'))

  expect(onSubmit).not.toHaveBeenCalled()
  expect(screen.getByText(/please provide values/i)).toBeInTheDocument()
})
```

---

## Performance Considerations

### Response Time Targets

| Operation | Target | Max Acceptable |
|-----------|--------|----------------|
| Extract variables | <10ms | 50ms |
| Inject variables | <10ms | 50ms |
| API key encryption | <5ms | 20ms |
| API key decryption | <5ms | 20ms |
| Database query (run record) | <50ms | 200ms |
| First token from LLM | <1s | 3s |
| SSE event delivery | <50ms | 200ms |

### Optimization Strategies

**1. Connection Pooling**

```python
# backend/app/db/session.py
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

**2. Caching API Keys**

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def get_cached_api_key(workspace_id: str, provider: str) -> str:
    # Cache decrypted keys for 5 minutes
    # Invalidate on key update
    pass
```

**3. Streaming Buffer Size**

- Accumulate small chunks to reduce SSE events
- Balance between latency and event overhead

```python
buffer = ""
buffer_size = 50  # characters

async for chunk in provider.stream_completion(...):
    buffer += chunk
    if len(buffer) >= buffer_size:
        yield buffer
        buffer = ""

if buffer:
    yield buffer  # Final chunk
```

---

## Deployment

### Environment Variables

**Backend (.env):**

```bash
# App
APP_NAME=Prompt Workbench
DEBUG=false
ENV=production

# Supabase
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-key
SUPABASE_JWT_SECRET=your-jwt-secret

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db

# Encryption (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
ENCRYPTION_KEY=your-base64-fernet-key

# CORS
CORS_ORIGINS=["https://yourdomain.com"]
```

**Frontend (.env.local):**

```bash
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
NEXT_PUBLIC_SUPABASE_URL=https://xxxxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
```

### Deployment Checklist

- [ ] Generate and securely store `ENCRYPTION_KEY`
- [ ] Configure CORS for production domain
- [ ] Set DEBUG=false
- [ ] Configure database connection pooling
- [ ] Enable SSL for database connections
- [ ] Set up error logging (Sentry)
- [ ] Configure rate limiting
- [ ] Test SSE streaming in production
- [ ] Verify API key encryption/decryption
- [ ] Load test with 100 concurrent users

---

## Migration from Sprint 2

### Database Migrations

**File:** `backend/alembic/versions/xxxxx_add_api_keys_and_runs.py`

```python
"""Add API keys and runs tables

Revision ID: xxxxx
Revises: previous_revision
Create Date: 2025-10-16
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    # Create api_keys table
    op.create_table(
        'api_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('encrypted_key', sa.Text(), nullable=False),
        sa.Column('is_default', sa.Boolean(), default=False),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('connection_status', sa.String()),
        sa.Column('last_tested_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ondelete='CASCADE')
    )

    op.create_index('idx_api_keys_workspace_provider', 'api_keys', ['workspace_id', 'provider'])

    # Create runs table
    op.create_table(
        'runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('prompt_id', postgresql.UUID(as_uuid=True)),
        sa.Column('flow_id', postgresql.UUID(as_uuid=True)),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('model', sa.String(), nullable=False),
        sa.Column('variables', postgresql.JSONB(), nullable=False),
        sa.Column('prompt_text', sa.Text(), nullable=False),
        sa.Column('response_text', sa.Text()),
        sa.Column('status', sa.String(), default='running'),
        sa.Column('error_message', sa.Text()),
        sa.Column('error_type', sa.String()),
        sa.Column('prompt_tokens', sa.Integer()),
        sa.Column('completion_tokens', sa.Integer()),
        sa.Column('total_tokens', sa.Integer()),
        sa.Column('cost_usd', sa.Numeric(10, 6)),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.Column('duration_ms', sa.Integer()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['prompt_id'], ['prompts.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['flow_id'], ['flows.id'], ondelete='SET NULL')
    )

    op.create_index('idx_runs_workspace', 'runs', ['workspace_id'])
    op.create_index('idx_runs_prompt', 'runs', ['prompt_id'])
    op.create_index('idx_runs_status', 'runs', ['status'])
    op.create_index('idx_runs_created', 'runs', ['created_at'], postgresql_using='btree', postgresql_ops={'created_at': 'DESC'})

def downgrade():
    op.drop_table('runs')
    op.drop_table('api_keys')
```

---

## Appendix

### Useful Commands

**Generate Fernet encryption key:**

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**Test API key encryption:**

```python
from cryptography.fernet import Fernet

key = Fernet.generate_key()
cipher = Fernet(key)

api_key = "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
encrypted = cipher.encrypt(api_key.encode())
decrypted = cipher.decrypt(encrypted).decode()

assert api_key == decrypted
print("Encryption test passed!")
```

**Test SSE streaming locally:**

```bash
curl -N http://localhost:8000/api/v1/prompts/{id}/run \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"provider":"openai","model":"gpt-3.5-turbo","variables":{"name":"Alice"}}'
```

### External Resources

- [OpenAI API Documentation](https://platform.openai.com/docs/api-reference)
- [Anthropic API Documentation](https://docs.anthropic.com/claude/reference/getting-started-with-the-api)
- [Google Gemini API Documentation](https://ai.google.dev/docs)
- [Server-Sent Events Specification](https://html.spec.whatwg.org/multipage/server-sent-events.html)
- [Cryptography (Python) Documentation](https://cryptography.io/)
- [FastAPI Streaming Responses](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse)

---

**Document Status:** Ready for Implementation
**Next Steps:** Create tasks.md with implementation checklist
**Reviewers:** Product Team, Engineering Team
**Last Updated:** October 16, 2025
