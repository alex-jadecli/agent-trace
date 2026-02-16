"""
Shared configuration for all team variants.

TeamConfig holds everything a variant runner needs: API keys, model,
MLflow tracking URI, project paths, and variant selection.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Literal, Optional

VariantName = Literal["python-sdk", "typescript-sdk", "cli", "claude-code-sdk"]

ALL_VARIANTS: list[VariantName] = [
    "python-sdk",
    "typescript-sdk",
    "cli",
    "claude-code-sdk",
]


@dataclass
class TeamConfig:
    """Configuration for a Jade Agent Teams session."""

    # Runtime variant
    variant: VariantName = "python-sdk"

    # Anthropic
    anthropic_api_key: str = ""
    model: str = "claude-sonnet-4-20250514"

    # MLflow
    mlflow_tracking_uri: str = "file:./mlruns"

    # Project
    project_dir: str = field(default_factory=os.getcwd)
    project_name: str = "jade-app"

    # Neon
    neon_api_key: str = ""
    neon_project_id: str = ""
    database_url: str = ""

    # Vercel
    vercel_token: str = ""
    vercel_org_id: str = ""
    vercel_project_id: str = ""

    # GitHub
    github_token: str = ""
    github_repo: str = ""

    @classmethod
    def from_env(cls, variant: Optional[VariantName] = None) -> TeamConfig:
        """Build config from environment variables + .env file."""
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass

        return cls(
            variant=variant or os.getenv("JADE_VARIANT", "python-sdk"),  # type: ignore[arg-type]
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
            model=os.getenv("JADE_MODEL", "claude-sonnet-4-20250514"),
            mlflow_tracking_uri=os.getenv("MLFLOW_TRACKING_URI", "file:./mlruns"),
            project_dir=os.getenv("JADE_PROJECT_DIR", os.getcwd()),
            project_name=os.getenv("JADE_PROJECT_NAME", "jade-app"),
            neon_api_key=os.getenv("NEON_API_KEY", ""),
            neon_project_id=os.getenv("NEON_PROJECT_ID", ""),
            database_url=os.getenv("DATABASE_URL", ""),
            vercel_token=os.getenv("VERCEL_TOKEN", ""),
            vercel_org_id=os.getenv("VERCEL_ORG_ID", ""),
            vercel_project_id=os.getenv("VERCEL_PROJECT_ID", ""),
            github_token=os.getenv("GITHUB_TOKEN", ""),
            github_repo=os.getenv("GITHUB_REPO", ""),
        )

    def validate(self) -> list[str]:
        """Return a list of missing-but-required config fields."""
        errors: list[str] = []
        if not self.anthropic_api_key:
            errors.append("ANTHROPIC_API_KEY is required")
        return errors
