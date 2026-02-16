"""
TypeScript SDK variant -- spawns agents using the @anthropic-ai/sdk npm package.

Each agent runs as a Node.js subprocess executing a generated TS script.
The Python side handles orchestration and collects results.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from textwrap import dedent
from typing import Any

from jade_agent_teams.core.config import TeamConfig
from jade_agent_teams.core.roles import TEAM_ROLES, Role, RoleName, ALL_ROLES
from jade_agent_teams.core.tools import ALL_TOOLS


def _generate_agent_script(role: Role, config: TeamConfig) -> str:
    """Generate a TypeScript file that runs one agent via @anthropic-ai/sdk."""
    tools_json = json.dumps(ALL_TOOLS, indent=2)
    system_prompt = role.system_prompt.replace("`", "\\`").replace("${", "\\${")

    return dedent(f"""\
        import Anthropic from "@anthropic-ai/sdk";
        import * as readline from "readline";

        const client = new Anthropic({{ apiKey: "{config.anthropic_api_key}" }});

        const systemPrompt = `{system_prompt}`;
        const tools: Anthropic.Tool[] = {tools_json};

        interface Message {{
          role: "user" | "assistant";
          content: any;
        }}

        const history: Message[] = [];

        async function chat(userMessage: string): Promise<string> {{
          history.push({{ role: "user", content: userMessage }});

          while (true) {{
            const response = await client.messages.create({{
              model: "{config.model}",
              max_tokens: 4096,
              system: systemPrompt,
              tools,
              messages: history,
            }});

            history.push({{ role: "assistant", content: response.content }});

            if (response.stop_reason !== "tool_use") {{
              return response.content
                .filter((b: any) => b.type === "text")
                .map((b: any) => b.text)
                .join("\\n");
            }}

            // Execute tool calls (stubbed -- real execution goes through Python executor)
            const toolResults = response.content
              .filter((b: any) => b.type === "tool_use")
              .map((b: any) => ({{
                type: "tool_result" as const,
                tool_use_id: b.id,
                content: `[TS stub] Tool ${{b.name}} called with ${{JSON.stringify(b.input)}}`,
              }}));

            history.push({{ role: "user", content: toolResults }});
          }}
        }}

        const rl = readline.createInterface({{ input: process.stdin, output: process.stdout }});

        function prompt() {{
          rl.question("{role.key}> ", async (input) => {{
            if (["exit", "quit", "q"].includes(input.trim().toLowerCase())) {{
              rl.close();
              return;
            }}
            if (!input.trim()) {{
              prompt();
              return;
            }}
            try {{
              const reply = await chat(input);
              console.log("\\n" + reply + "\\n");
            }} catch (e: any) {{
              console.error("Error:", e.message);
            }}
            prompt();
          }});
        }}

        console.log("\\nJade Teams [typescript-sdk] - {role.name}");
        console.log("Model: {config.model}");
        console.log("Type 'exit' to quit.\\n");
        prompt();
    """)


class TypeScriptSDKAgent:
    """Single agent that runs as a TS subprocess."""

    def __init__(self, role: Role, config: TeamConfig, agent_id: str):
        self.role = role
        self.config = config
        self.agent_id = agent_id

    def generate_script(self, output_dir: Path) -> Path:
        """Write the TS agent script to disk and return its path."""
        script = _generate_agent_script(self.role, self.config)
        out = output_dir / f"{self.role.key}.ts"
        out.write_text(script, encoding="utf-8")
        return out


class TypeScriptSDKTeam:
    """Manages all 6 agents under the TypeScript SDK variant."""

    def __init__(self, config: TeamConfig):
        self.config = config
        self.agents: dict[RoleName, TypeScriptSDKAgent] = {}

        for idx, role_key in enumerate(ALL_ROLES):
            role = TEAM_ROLES[role_key]
            self.agents[role_key] = TypeScriptSDKAgent(role, config, f"agent-{idx}")

    def scaffold(self, output_dir: Path | None = None) -> Path:
        """
        Generate all 6 agent TS scripts + a package.json into output_dir.

        Returns the output directory path.
        """
        out = output_dir or Path(self.config.project_dir) / ".jade-ts-agents"
        out.mkdir(parents=True, exist_ok=True)

        # Write package.json
        pkg = {
            "name": "jade-ts-agents",
            "private": True,
            "type": "module",
            "scripts": {
                role_key: f"npx tsx {role_key}.ts"
                for role_key in ALL_ROLES
            },
            "dependencies": {
                "@anthropic-ai/sdk": "^0.39.0",
            },
            "devDependencies": {
                "tsx": "^4.0.0",
                "typescript": "^5.0.0",
            },
        }
        (out / "package.json").write_text(json.dumps(pkg, indent=2), encoding="utf-8")

        # Write agent scripts
        for role_key, agent in self.agents.items():
            agent.generate_script(out)

        return out

    def launch_agent(self, role_key: RoleName, output_dir: Path | None = None) -> subprocess.Popen:
        """Launch a single agent as a subprocess."""
        out = output_dir or Path(self.config.project_dir) / ".jade-ts-agents"
        script = out / f"{role_key}.ts"
        if not script.exists():
            self.scaffold(out)
        return subprocess.Popen(
            ["npx", "tsx", str(script)],
            cwd=str(out),
        )
