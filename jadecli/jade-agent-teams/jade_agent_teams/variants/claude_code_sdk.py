"""
Claude Code SDK variant -- uses the Claude Code CLI / Agent SDK.

This variant generates a Claude Code project config (CLAUDE.md + hooks)
that sets up agents as Claude Code sub-agents. It can also invoke
claude-code programmatically via subprocess.

Requires: claude-code CLI installed (npm install -g @anthropic-ai/claude-code)
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from textwrap import dedent
from typing import Any, Optional

from jade_agent_teams.core.config import TeamConfig
from jade_agent_teams.core.roles import TEAM_ROLES, Role, RoleName, ALL_ROLES


def _claude_code_available() -> bool:
    """Check if the claude CLI is installed."""
    try:
        result = subprocess.run(
            ["claude", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


class ClaudeCodeAgent:
    """Single agent that runs via the Claude Code CLI."""

    def __init__(self, role: Role, config: TeamConfig, agent_id: str):
        self.role = role
        self.config = config
        self.agent_id = agent_id

    def send(self, message: str) -> str:
        """Send a message to this agent via `claude -p` and return the response."""
        full_prompt = f"[System: {self.role.system_prompt}]\n\nUser: {message}"

        try:
            result = subprocess.run(
                [
                    "claude",
                    "-p", full_prompt,
                    "--model", self.config.model,
                    "--output-format", "text",
                ],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=self.config.project_dir,
            )
            if result.returncode != 0:
                return f"Claude Code error: {result.stderr}"
            return result.stdout.strip()
        except FileNotFoundError:
            return "Error: claude CLI not found. Install: npm install -g @anthropic-ai/claude-code"
        except subprocess.TimeoutExpired:
            return "Error: Claude Code request timed out (120s)"


class ClaudeCodeTeam:
    """Manages all 6 agents under the Claude Code SDK variant."""

    def __init__(self, config: TeamConfig):
        self.config = config
        self.agents: dict[RoleName, ClaudeCodeAgent] = {}

        for idx, role_key in enumerate(ALL_ROLES):
            role = TEAM_ROLES[role_key]
            self.agents[role_key] = ClaudeCodeAgent(role, config, f"agent-{idx}")

    def scaffold(self, output_dir: Path | None = None) -> Path:
        """
        Generate CLAUDE.md and .claude/ config for using agents within
        a Claude Code session.

        Returns the output directory.
        """
        out = output_dir or Path(self.config.project_dir)

        # Generate CLAUDE.md with team context
        claude_md = self._generate_claude_md()
        (out / "CLAUDE.md").write_text(claude_md, encoding="utf-8")

        # Generate .claude/settings.json
        claude_dir = out / ".claude"
        claude_dir.mkdir(exist_ok=True)
        settings = self._generate_settings()
        (claude_dir / "settings.json").write_text(
            json.dumps(settings, indent=2), encoding="utf-8"
        )

        # Generate agent prompt files for sub-agent invocation
        agents_dir = out / ".claude" / "agents"
        agents_dir.mkdir(exist_ok=True)
        for role_key in ALL_ROLES:
            role = TEAM_ROLES[role_key]
            prompt_file = agents_dir / f"{role_key}.md"
            prompt_file.write_text(role.system_prompt, encoding="utf-8")

        return out

    def send(self, role_key: RoleName, message: str) -> str:
        """Send a message to a specific agent."""
        return self.agents[role_key].send(message)

    def run_repl(self, role_key: RoleName | None = None):
        """Start an interactive REPL for one agent."""
        role_key = role_key or "orchestrator"
        agent = self.agents[role_key]

        if not _claude_code_available():
            print("Claude Code CLI not found.")
            print("Install: npm install -g @anthropic-ai/claude-code")
            print("Falling back to Python SDK variant.\n")
            from jade_agent_teams.variants.python_sdk import PythonSDKTeam
            team = PythonSDKTeam(self.config)
            team.run_repl(role_key)
            return

        print(f"\nJade Teams [claude-code-sdk] - {agent.role.name}")
        print(f"Model: {self.config.model}")
        print(f"Type 'exit' to quit.\n")

        while True:
            try:
                user_input = input(f"{role_key}> ")
                if user_input.strip().lower() in ("exit", "quit", "q"):
                    break
                if not user_input.strip():
                    continue
                response = agent.send(user_input)
                print(f"\n{response}\n")
            except KeyboardInterrupt:
                print(f"\n{agent.role.name} interrupted.")
                break

    def _generate_claude_md(self) -> str:
        """Generate a CLAUDE.md that describes the team setup."""
        return dedent("""\
            # Jade Agent Teams

            This project uses a 6-agent TDD development team:

            | Agent | Role |
            |-------|------|
            | Orchestrator | Plans and coordinates tasks |
            | Deployer | CI/CD, Vercel, Neon, GitHub Actions |
            | Frontend | React/Next.js components |
            | Backend | Neon Postgres, Prisma, API routes |
            | SDM | TDD enforcement (red-green-refactor) |
            | MLflow Assistant | Tracing, performance analysis |

            ## TDD Workflow

            1. **RED**: SDM writes failing tests
            2. **GREEN**: Frontend/Backend implement until tests pass
            3. **REFACTOR**: MLflow Assistant analyzes, SDM reviews
            4. **DEPLOY**: Deployer ships to Vercel + Neon

            ## Stack

            - Next.js 15 (App Router) + TypeScript
            - Neon Postgres + Prisma
            - Vercel (deploy) + GitHub Actions (CI)
            - Vitest + Playwright (testing)
            - MLflow (tracing)

            ## Agent Prompts

            Individual agent prompts are in `.claude/agents/`.
        """)

    def _generate_settings(self) -> dict:
        """Generate .claude/settings.json."""
        return {
            "permissions": {
                "allow": [
                    "Bash(npm run *)",
                    "Bash(npx *)",
                    "Bash(git *)",
                    "Bash(neonctl *)",
                    "Bash(npx prisma *)",
                    "Bash(npx vitest *)",
                    "Bash(npx playwright *)",
                ],
            },
        }
