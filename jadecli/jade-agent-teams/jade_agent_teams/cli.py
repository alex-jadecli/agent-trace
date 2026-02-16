"""
CLI entry point for jade-team command.

Usage:
    jade-team init [--name myapp]           # Scaffold a new project
    jade-team run [--variant python-sdk]    # Launch agent team
    jade-team agent --role orchestrator     # Run a single agent REPL
    jade-team scaffold-ts                   # Generate TS agent scripts
    jade-team scaffold-claude               # Generate Claude Code config
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click

from jade_agent_teams.core.config import TeamConfig, ALL_VARIANTS, VariantName
from jade_agent_teams.core.roles import ALL_ROLES, RoleName


@click.group()
@click.version_option(package_name="jade-agent-teams")
def cli():
    """Jade Agent Teams -- 6-agent TDD dev team with 4 runtime variants."""
    pass


@cli.command()
@click.option("--name", default="jade-app", help="Project name.")
@click.option("--output", "-o", default=None, help="Output directory.")
def init(name: str, output: Optional[str]):
    """Scaffold a new Next.js + Neon + Vercel project with GitHub Actions CI."""
    config = TeamConfig.from_env()
    config.project_name = name

    from jade_agent_teams.templates.scaffold import scaffold_project

    out_path = Path(output) if output else None
    result = scaffold_project(config, out_path)
    click.echo(f"Project scaffolded at: {result}")
    click.echo()
    click.echo("Next steps:")
    click.echo(f"  cd {result}")
    click.echo("  npm install")
    click.echo("  cp .env.example .env  # fill in your keys")
    click.echo("  npx prisma migrate dev --name init")
    click.echo("  npm run dev")


@cli.command()
@click.option(
    "--variant", "-v",
    type=click.Choice(ALL_VARIANTS),
    default="python-sdk",
    help="Runtime variant.",
)
@click.option(
    "--role", "-r",
    type=click.Choice(ALL_ROLES),
    default="orchestrator",
    help="Which agent to run (for single-agent mode).",
)
def run(variant: str, role: str):
    """Launch the agent team."""
    from jade_agent_teams.launcher import launch_team
    launch_team(variant=variant, role=role)  # type: ignore[arg-type]


@cli.command()
@click.option(
    "--role", "-r",
    type=click.Choice(ALL_ROLES),
    default="orchestrator",
    help="Agent role.",
)
@click.option(
    "--variant", "-v",
    type=click.Choice(ALL_VARIANTS),
    default="python-sdk",
    help="Runtime variant.",
)
def agent(role: str, variant: str):
    """Run a single agent in REPL mode."""
    from jade_agent_teams.launcher import launch_team
    launch_team(variant=variant, role=role)  # type: ignore[arg-type]


@cli.command("scaffold-ts")
@click.option("--output", "-o", default=None, help="Output directory.")
def scaffold_ts(output: Optional[str]):
    """Generate TypeScript SDK agent scripts."""
    config = TeamConfig.from_env()
    from jade_agent_teams.variants.typescript_sdk import TypeScriptSDKTeam
    team = TypeScriptSDKTeam(config)
    out = team.scaffold(Path(output) if output else None)
    click.echo(f"TypeScript agents scaffolded at: {out}")
    click.echo(f"Run: cd {out} && npm install && npm run orchestrator")


@cli.command("scaffold-claude")
@click.option("--output", "-o", default=None, help="Output directory.")
def scaffold_claude(output: Optional[str]):
    """Generate Claude Code SDK config (CLAUDE.md + .claude/)."""
    config = TeamConfig.from_env()
    from jade_agent_teams.variants.claude_code_sdk import ClaudeCodeTeam
    team = ClaudeCodeTeam(config)
    out = team.scaffold(Path(output) if output else None)
    click.echo(f"Claude Code config scaffolded at: {out}")
    click.echo("Agent prompts are in .claude/agents/")


def main():
    cli()


if __name__ == "__main__":
    main()
