"""
Demo Data Seed Script

Seeds the database with sample data for Sprint 3:
- Test API keys (encrypted)
- Sample prompts with variables
- Sample runs in history

Usage:
    python scripts/seed_demo_data.py --workspace-id <uuid>

Note: Requires a valid workspace_id and user_id from an existing account.
"""

import asyncio
import sys
import argparse
from pathlib import Path
from uuid import UUID, uuid4
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.schemas.api_key import APIKey
from app.schemas.prompt import Prompt
from app.schemas.run import Run
from app.services.api_key_service import api_key_service


async def seed_demo_data(workspace_id: UUID, user_id: UUID):
    """Seed demo data for a workspace."""
    settings = get_settings()

    # Create async engine
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        print("🌱 Seeding demo data...")
        print(f"   Workspace ID: {workspace_id}")
        print(f"   User ID: {user_id}")
        print()

        # 1. Seed API Keys (Test keys - these won't work for real requests)
        print("📝 Creating demo API keys...")

        api_keys_data = [
            {
                "provider": "openai",
                "name": "Demo OpenAI Key",
                "test_key": "sk-demo-openai-key-12345678901234567890",
                "is_default": True
            },
            {
                "provider": "anthropic",
                "name": "Demo Anthropic Key",
                "test_key": "sk-ant-demo-anthropic-key-1234567890",
                "is_default": True
            },
            {
                "provider": "google",
                "name": "Demo Google Key",
                "test_key": "AIzaSyDemo-Google-Key-1234567890",
                "is_default": True
            }
        ]

        created_keys = []
        for key_data in api_keys_data:
            # Encrypt the test key
            encrypted_key = api_key_service.encrypt(key_data["test_key"])

            api_key = APIKey(
                id=uuid4(),
                workspace_id=workspace_id,
                provider=key_data["provider"],
                name=key_data["name"],
                encrypted_key=encrypted_key,
                is_default=key_data["is_default"],
                is_active=True,
                connection_status="untested",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            session.add(api_key)
            created_keys.append(api_key)
            print(f"   ✓ {key_data['name']}")

        await session.commit()
        print()

        # 2. Seed Sample Prompts with Variables
        print("📝 Creating sample prompts...")

        prompts_data = [
            {
                "name": "Welcome Email Generator",
                "description": "Generate a personalized welcome email for new users",
                "content": "Write a friendly welcome email for {{name}} who just signed up for {{product}}. Mention that they can reach us at {{support_email}} for any questions.",
                "tags": ["email", "onboarding", "customer-success"],
                "variables": ["name", "product", "support_email"]
            },
            {
                "name": "Blog Post Outline",
                "description": "Create a detailed outline for a blog post",
                "content": "Create a comprehensive blog post outline about {{topic}}. The target audience is {{audience}} and the tone should be {{tone}}. Include 5-7 main sections with bullet points.",
                "tags": ["content", "blog", "writing"],
                "variables": ["topic", "audience", "tone"]
            },
            {
                "name": "Code Review Summary",
                "description": "Summarize code changes and suggest improvements",
                "content": "Review the following {{language}} code and provide:\n1. A summary of what the code does\n2. Potential issues or bugs\n3. Suggestions for improvement\n4. Security concerns\n\nCode:\n{{code}}",
                "tags": ["development", "code-review", "engineering"],
                "variables": ["language", "code"]
            },
            {
                "name": "Meeting Notes Summary",
                "description": "Summarize meeting notes into action items",
                "content": "Summarize the following meeting notes about {{meeting_topic}}. Extract:\n- Key decisions made\n- Action items with owners\n- Follow-up questions\n- Next steps\n\nMeeting Notes:\n{{notes}}",
                "tags": ["productivity", "meetings", "summaries"],
                "variables": ["meeting_topic", "notes"]
            },
            {
                "name": "Social Media Post",
                "description": "Generate engaging social media content",
                "content": "Create a {{platform}} post about {{topic}}. The tone should be {{tone}} and include relevant hashtags. Target length: {{length}} characters.",
                "tags": ["social-media", "marketing", "content"],
                "variables": ["platform", "topic", "tone", "length"]
            }
        ]

        created_prompts = []
        for prompt_data in prompts_data:
            prompt = Prompt(
                id=uuid4(),
                workspace_id=workspace_id,
                user_id=user_id,
                name=prompt_data["name"],
                description=prompt_data["description"],
                content=prompt_data["content"],
                tags=prompt_data["tags"],
                variables=prompt_data["variables"],
                version=1,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            session.add(prompt)
            created_prompts.append(prompt)
            print(f"   ✓ {prompt_data['name']}")

        await session.commit()
        print()

        # 3. Seed Sample Runs (History)
        print("📝 Creating sample run history...")

        # Create some sample runs for the first prompt
        if created_prompts:
            welcome_prompt = created_prompts[0]

            runs_data = [
                {
                    "provider": "openai",
                    "model": "gpt-3.5-turbo",
                    "variables": {
                        "name": "Alice Johnson",
                        "product": "Prompt Workbench",
                        "support_email": "support@promptworkbench.com"
                    },
                    "response": "Dear Alice Johnson,\n\nWelcome to Prompt Workbench! We're thrilled to have you join our community of prompt engineering enthusiasts.\n\nPrompt Workbench is designed to help you create, test, and manage your AI prompts with ease. We hope you'll find it invaluable for your workflow.\n\nIf you have any questions or need assistance, please don't hesitate to reach out to us at support@promptworkbench.com. Our team is always happy to help!\n\nHappy prompting!\n\nBest regards,\nThe Prompt Workbench Team",
                    "status": "completed",
                    "prompt_tokens": 45,
                    "completion_tokens": 98,
                    "cost": 0.0002,
                    "duration_ms": 1250
                },
                {
                    "provider": "openai",
                    "model": "gpt-4",
                    "variables": {
                        "name": "Bob Smith",
                        "product": "Prompt Workbench Pro",
                        "support_email": "help@promptworkbench.com"
                    },
                    "response": "Hello Bob Smith,\n\nThank you for choosing Prompt Workbench Pro! We're excited to support you on your AI journey.\n\nWith Pro features, you'll have access to advanced prompt versioning, team collaboration, and priority support. We're confident these tools will supercharge your productivity.\n\nShould you need any help getting started or have questions, our support team is available at help@promptworkbench.com.\n\nWelcome aboard!\n\nWarm regards,\nPrompt Workbench Team",
                    "status": "completed",
                    "prompt_tokens": 48,
                    "completion_tokens": 92,
                    "cost": 0.0042,
                    "duration_ms": 2100
                },
                {
                    "provider": "anthropic",
                    "model": "claude-3-haiku-20240307",
                    "variables": {
                        "name": "Charlie Brown",
                        "product": "Prompt Workbench",
                        "support_email": "support@promptworkbench.com"
                    },
                    "status": "failed",
                    "error_message": "Invalid API key",
                    "error_code": "invalid_api_key"
                }
            ]

            for i, run_data in enumerate(runs_data):
                # Stagger created_at times
                created_at = datetime.utcnow() - timedelta(hours=24-i*8)

                total_tokens = None
                if run_data["status"] == "completed":
                    total_tokens = run_data["prompt_tokens"] + run_data["completion_tokens"]

                run = Run(
                    id=uuid4(),
                    workspace_id=workspace_id,
                    prompt_id=welcome_prompt.id,
                    user_id=user_id,
                    provider=run_data["provider"],
                    model=run_data["model"],
                    variables=run_data["variables"],
                    prompt_text=welcome_prompt.content,  # Would be with variables injected
                    response_text=run_data.get("response"),
                    status=run_data["status"],
                    error_message=run_data.get("error_message"),
                    error_code=run_data.get("error_code"),
                    prompt_tokens=run_data.get("prompt_tokens"),
                    completion_tokens=run_data.get("completion_tokens"),
                    total_tokens=total_tokens,
                    cost=run_data.get("cost"),
                    duration_ms=run_data.get("duration_ms"),
                    created_at=created_at,
                    updated_at=created_at
                )
                session.add(run)
                status_emoji = "✓" if run.status == "completed" else "✗"
                print(f"   {status_emoji} {run.provider}/{run.model} - {run.status}")

            await session.commit()
            print()

        print("✅ Demo data seeded successfully!")
        print()
        print("🎯 Next steps:")
        print("   1. Login to your account")
        print("   2. View prompts at /prompts")
        print("   3. Check API keys at /settings/api-keys")
        print("   4. See run history at /runs")
        print()
        print("⚠️  Note: The demo API keys are for display only and won't work for real requests.")
        print("   Add your own API keys to execute prompts!")


async def main():
    parser = argparse.ArgumentParser(description="Seed demo data for Sprint 3")
    parser.add_argument("--workspace-id", required=True, help="Workspace UUID")
    parser.add_argument("--user-id", required=True, help="User UUID")

    args = parser.parse_args()

    try:
        workspace_id = UUID(args.workspace_id)
        user_id = UUID(args.user_id)
    except ValueError as e:
        print(f"❌ Invalid UUID format: {e}")
        sys.exit(1)

    await seed_demo_data(workspace_id, user_id)


if __name__ == "__main__":
    asyncio.run(main())
