- If you don't know something, ask me. dont guess, and don't assume. Just ask.
- Do things right the first time. Creating work arounds and short cuts to force something always ends poorly.
- Always solve the root cause rather than create a workaround. 

## Environment Setup

### Virtual Environment
- **Backend**: Uses Python 3.13.5 with a virtual environment
- **Location**: `backend/venv/`
- **Activation**: Always activate before running Python/Alembic commands:
  ```bash
  source backend/venv/bin/activate
  ```
- **From project root**: Use `source backend/venv/bin/activate`
- **From backend directory**: Use `source venv/bin/activate`

### Running Commands
- **Alembic migrations**: Must activate venv first
  ```bash
  source backend/venv/bin/activate
  alembic current
  alembic upgrade head
  alembic revision --autogenerate -m "description"
  ```
- **Python scripts**: Always run with activated venv
- **Database**: PostgreSQL via Supabase (connection string in .env)