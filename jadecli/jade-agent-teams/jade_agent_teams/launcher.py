"""
Unified launcher -- the single entry point for all variants.

    from jade_agent_teams import launch_team
    launch_team(variant="python-sdk")
"""

from __future__ import annotations

from typing import Optional

from jade_agent_teams.core.config import TeamConfig, VariantName
from jade_agent_teams.core.roles import RoleName


def launch_team(
    variant: Optional[VariantName] = None,
    role: Optional[RoleName] = None,
    config: Optional[TeamConfig] = None,
):
    """
    Launch the Jade Agent Teams with the specified variant.

    Args:
        variant: Runtime variant (python-sdk, typescript-sdk, cli, claude-code-sdk).
                 Defaults to config.variant or "python-sdk".
        role:    Which agent to run in REPL mode (default: orchestrator).
        config:  Pre-built config. If None, loads from environment.
    """
    if config is None:
        config = TeamConfig.from_env(variant)
    elif variant:
        config.variant = variant

    errors = config.validate()
    if errors:
        for e in errors:
            print(f"Config error: {e}")
        return

    match config.variant:
        case "python-sdk":
            from jade_agent_teams.variants.python_sdk import PythonSDKTeam
            team = PythonSDKTeam(config)
            team.run_repl(role)

        case "typescript-sdk":
            from jade_agent_teams.variants.typescript_sdk import TypeScriptSDKTeam
            team = TypeScriptSDKTeam(config)
            out = team.scaffold()
            print(f"TypeScript agents scaffolded at: {out}")
            print(f"Run: cd {out} && npm install && npm run orchestrator")

        case "cli":
            from jade_agent_teams.variants.cli_variant import CLITeam
            cli_team = CLITeam(config)
            import asyncio
            asyncio.run(cli_team.launch_iterm2())

        case "claude-code-sdk":
            from jade_agent_teams.variants.claude_code_sdk import ClaudeCodeTeam
            team = ClaudeCodeTeam(config)
            team.run_repl(role)

        case _:
            print(f"Unknown variant: {config.variant}")
