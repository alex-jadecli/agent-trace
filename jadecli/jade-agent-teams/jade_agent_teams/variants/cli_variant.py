"""
CLI variant -- spawns agents as subprocess REPLs with iTerm2 pane layout.

This is the closest to the original jade_team.py: each agent gets its
own terminal pane in a 2x3 grid. Falls back to sequential mode when
iTerm2 is not available.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from jade_agent_teams.core.config import TeamConfig
from jade_agent_teams.core.roles import TEAM_ROLES, ALL_ROLES, RoleName


class CLITeam:
    """Launch agents as CLI subprocesses, optionally in iTerm2 panes."""

    def __init__(self, config: TeamConfig):
        self.config = config

    # ------------------------------------------------------------------
    # iTerm2 grid launcher
    # ------------------------------------------------------------------

    async def launch_iterm2(self):
        """Create a 2x3 iTerm2 grid with one agent per pane."""
        try:
            import iterm2
        except ImportError:
            print("iterm2 package not installed. Install with: pip install iterm2")
            print("Falling back to sequential mode.\n")
            self.launch_sequential()
            return

        async def _launch(connection):
            app = await iterm2.async_get_app(connection)
            window = app.current_terminal_window

            if window is None:
                window = await iterm2.Window.async_create(connection)

            tab = window.current_tab
            session = tab.current_session

            # Split into 3 columns
            right1 = await session.async_split_pane(vertical=True)
            right2 = await right1.async_split_pane(vertical=True)

            # Split each column into 2 rows
            top_sessions = [session, right1, right2]
            bottom_sessions = []
            for s in top_sessions:
                bottom = await s.async_split_pane(vertical=False)
                bottom_sessions.append(bottom)

            all_sessions = top_sessions + bottom_sessions

            for idx, (sess, role_key) in enumerate(zip(all_sessions, ALL_ROLES)):
                name = TEAM_ROLES[role_key].name
                await sess.async_set_name(name)

                cmd = self._agent_command(role_key, idx)
                await sess.async_send_text(cmd + "\n")

            _print_grid()

        try:
            import iterm2
            iterm2.run_until_complete(_launch)
        except Exception as e:
            print(f"iTerm2 launch failed: {e}")
            print("Falling back to sequential mode.\n")
            self.launch_sequential()

    # ------------------------------------------------------------------
    # Sequential fallback (no iTerm2)
    # ------------------------------------------------------------------

    def launch_sequential(self, role_key: Optional[RoleName] = None):
        """Run a single agent REPL in the current terminal."""
        role_key = role_key or "orchestrator"

        # Import here to avoid circular dep
        from jade_agent_teams.variants.python_sdk import PythonSDKTeam

        team = PythonSDKTeam(self.config)
        team.run_repl(role_key)

    # ------------------------------------------------------------------
    # Subprocess launcher (for tmux / other multiplexers)
    # ------------------------------------------------------------------

    def launch_subprocesses(self) -> list[subprocess.Popen]:
        """Launch all 6 agents as background subprocesses."""
        procs: list[subprocess.Popen] = []
        for idx, role_key in enumerate(ALL_ROLES):
            cmd = self._agent_command(role_key, idx)
            proc = subprocess.Popen(
                cmd,
                shell=True,
                cwd=self.config.project_dir,
            )
            procs.append(proc)
        return procs

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _agent_command(self, role_key: RoleName, idx: int) -> str:
        """Build the shell command to launch a single agent subprocess."""
        python = sys.executable
        return (
            f"AGENT_ROLE={role_key} "
            f"AGENT_ID=agent-{idx} "
            f"ANTHROPIC_API_KEY={self.config.anthropic_api_key} "
            f"JADE_MODEL={self.config.model} "
            f"MLFLOW_TRACKING_URI={self.config.mlflow_tracking_uri} "
            f"JADE_PROJECT_DIR={self.config.project_dir} "
            f"{python} -m jade_agent_teams.variants.cli_variant --agent"
        )


def _print_grid():
    print("\nAgent layout (2x3 grid):")
    print("+----------------+----------------+----------------+")
    print("| Orchestrator   |   Deployer     |   Frontend     |")
    print("+----------------+----------------+----------------+")
    print("|   Backend      |     SDM        |   MLflow Asst  |")
    print("+----------------+----------------+----------------+")
    print()


# ---------------------------------------------------------------------------
# Subprocess entry point: python -m jade_agent_teams.variants.cli_variant --agent
# ---------------------------------------------------------------------------

def _agent_main():
    """Entry point when launched as a subprocess."""
    role_key = os.getenv("AGENT_ROLE")
    agent_id = os.getenv("AGENT_ID", "agent-0")

    if not role_key or role_key not in TEAM_ROLES:
        print(f"Invalid AGENT_ROLE: {role_key}")
        print(f"Valid roles: {', '.join(ALL_ROLES)}")
        sys.exit(1)

    config = TeamConfig.from_env()
    errors = config.validate()
    if errors:
        for e in errors:
            print(f"Config error: {e}")
        sys.exit(1)

    from jade_agent_teams.variants.python_sdk import PythonSDKTeam

    team = PythonSDKTeam(config)
    team.run_repl(role_key)  # type: ignore[arg-type]


if __name__ == "__main__":
    if "--agent" in sys.argv:
        _agent_main()
