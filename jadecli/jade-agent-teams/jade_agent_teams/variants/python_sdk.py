"""
Python SDK variant -- uses the anthropic Python package directly.

This is the default variant. Each agent runs as a Python coroutine
with its own conversation history, and tool calls are executed locally.
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any

import anthropic
import mlflow

from jade_agent_teams.core.config import TeamConfig
from jade_agent_teams.core.executor import execute_tool
from jade_agent_teams.core.roles import TEAM_ROLES, Role, RoleName, ALL_ROLES
from jade_agent_teams.core.tools import ALL_TOOLS


class PythonSDKAgent:
    """Single agent backed by the anthropic Python SDK."""

    def __init__(self, role: Role, config: TeamConfig, agent_id: str):
        self.role = role
        self.config = config
        self.agent_id = agent_id
        self.history: list[dict[str, Any]] = []
        self.client = anthropic.Anthropic(api_key=config.anthropic_api_key)

    def chat(self, user_message: str) -> str:
        """Send a message and return the final assistant text (with tool loop)."""
        self.history.append({"role": "user", "content": user_message})

        while True:
            response = self.client.messages.create(
                model=self.config.model,
                max_tokens=4096,
                system=self.role.system_prompt,
                tools=ALL_TOOLS,
                messages=self.history,
            )

            # Collect the full content block list
            self.history.append({"role": "assistant", "content": response.content})

            # If the model stopped without tool use, we're done
            if response.stop_reason != "tool_use":
                return _extract_text(response.content)

            # Execute each tool call and feed results back
            tool_results: list[dict[str, Any]] = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input, self.config)
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        }
                    )

            self.history.append({"role": "user", "content": tool_results})


class PythonSDKTeam:
    """Manages all 6 agents under the Python SDK variant."""

    def __init__(self, config: TeamConfig):
        self.config = config
        self.agents: dict[RoleName, PythonSDKAgent] = {}

        for idx, role_key in enumerate(ALL_ROLES):
            role = TEAM_ROLES[role_key]
            self.agents[role_key] = PythonSDKAgent(role, config, f"agent-{idx}")

    def run_repl(self, role_key: RoleName | None = None):
        """
        Start an interactive REPL for one agent (default: orchestrator).

        For multi-pane setups, launch one process per role with --role.
        """
        role_key = role_key or "orchestrator"
        agent = self.agents[role_key]

        print(f"\nJade Teams [{self.config.variant}] - {agent.role.name}")
        print(f"Model: {self.config.model}")
        print(f"MLflow: {self.config.mlflow_tracking_uri}")
        print(f"Type 'exit' to quit.\n")

        mlflow.anthropic.autolog()
        if self.config.mlflow_tracking_uri:
            mlflow.set_tracking_uri(self.config.mlflow_tracking_uri)

        with mlflow.start_run(run_name=f"{role_key}-{agent.agent_id}"):
            while True:
                try:
                    user_input = input(f"{role_key}> ")
                    if user_input.strip().lower() in ("exit", "quit", "q"):
                        break
                    if not user_input.strip():
                        continue
                    response = agent.chat(user_input)
                    print(f"\n{response}\n")
                except KeyboardInterrupt:
                    print(f"\n{agent.role.name} interrupted.")
                    break
                except Exception as e:
                    print(f"Error: {e}")

    def send(self, role_key: RoleName, message: str) -> str:
        """Programmatic: send a message to a specific agent and get the reply."""
        return self.agents[role_key].chat(message)


def _extract_text(content: list) -> str:
    """Pull text blocks out of an API response content list."""
    parts = []
    for block in content:
        if hasattr(block, "text"):
            parts.append(block.text)
    return "\n".join(parts)
