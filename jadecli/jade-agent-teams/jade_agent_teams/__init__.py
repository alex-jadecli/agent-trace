"""
Jade Agent Teams: 6-agent TDD dev team with 4 runtime variants.

Agents: Orchestrator, Deployer, Frontend, Backend, SDM, MLflow Assistant
Variants: Python SDK, TypeScript SDK, CLI, Claude Code SDK

Usage:
    from jade_agent_teams import launch_team, TeamConfig
    launch_team(variant="python-sdk")
"""

__version__ = "0.1.0"

from jade_agent_teams.core.roles import TEAM_ROLES, get_role
from jade_agent_teams.core.config import TeamConfig
from jade_agent_teams.launcher import launch_team

__all__ = [
    "TEAM_ROLES",
    "get_role",
    "TeamConfig",
    "launch_team",
]
