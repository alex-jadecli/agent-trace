"""
Tool executor -- actually runs tool calls returned by the model.

This is shared across Python-side variants (python-sdk, cli).
The TypeScript and Claude Code SDK variants have their own execution
paths but can call back into this for deploy/test helpers.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

from jade_agent_teams.core.config import TeamConfig


def execute_tool(
    tool_name: str,
    tool_input: dict[str, Any],
    config: TeamConfig,
) -> str:
    """
    Execute a tool call and return the result as a string.

    This is intentionally simple -- each tool maps to a filesystem or
    subprocess operation. No sandboxing yet (prototype).
    """
    root = Path(config.project_dir)

    match tool_name:
        case "read_file":
            return _read_file(root, tool_input["path"])
        case "write_file":
            return _write_file(root, tool_input["path"], tool_input["content"])
        case "edit_file":
            return _edit_file(
                root, tool_input["path"], tool_input["old_string"], tool_input["new_string"]
            )
        case "shell":
            return _shell(root, tool_input["command"], tool_input.get("working_dir"))
        case "search":
            return _search(root, tool_input["pattern"], tool_input.get("mode", "files"), tool_input.get("path"))
        case "git":
            return _shell(root, f"git {tool_input['args']}")
        case "deploy":
            return _deploy(config, tool_input["target"], tool_input.get("branch"))
        case "test":
            return _test(root, tool_input["suite"], tool_input.get("filter"))
        case _:
            return f"Unknown tool: {tool_name}"


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

def _read_file(root: Path, path: str) -> str:
    target = _resolve(root, path)
    if not target.exists():
        return f"File not found: {target}"
    return target.read_text(encoding="utf-8", errors="replace")


def _write_file(root: Path, path: str, content: str) -> str:
    target = _resolve(root, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} bytes to {target}"


def _edit_file(root: Path, path: str, old: str, new: str) -> str:
    target = _resolve(root, path)
    if not target.exists():
        return f"File not found: {target}"
    text = target.read_text(encoding="utf-8")
    if old not in text:
        return f"String not found in {target}"
    text = text.replace(old, new, 1)
    target.write_text(text, encoding="utf-8")
    return f"Replaced in {target}"


def _shell(root: Path, command: str, working_dir: str | None = None) -> str:
    cwd = _resolve(root, working_dir) if working_dir else root
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = result.stdout
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"
        if result.returncode != 0:
            output += f"\nExit code: {result.returncode}"
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return "Command timed out (60s limit)"


def _search(root: Path, pattern: str, mode: str, path: str | None) -> str:
    base = _resolve(root, path) if path else root
    if mode == "content":
        return _shell(root, f"grep -rn '{pattern}' {base} --include='*' | head -50")
    # Default: file search
    return _shell(root, f"find {base} -name '{pattern}' | head -50")


def _deploy(config: TeamConfig, target: str, branch: str | None) -> str:
    match target:
        case "vercel-preview":
            if not config.vercel_token:
                return "VERCEL_TOKEN not set. Run: export VERCEL_TOKEN=..."
            cmd = "npx vercel"
            if branch:
                cmd += f" --build-env BRANCH={branch}"
            return _shell(Path(config.project_dir), cmd)
        case "vercel-production":
            return _shell(Path(config.project_dir), "npx vercel --prod")
        case "neon-branch":
            if not config.neon_api_key:
                return "NEON_API_KEY not set. Run: export NEON_API_KEY=..."
            name = branch or "preview"
            return _shell(
                Path(config.project_dir),
                f"neonctl branches create --name {name} --project-id {config.neon_project_id}",
            )
        case "neon-migrate":
            return _shell(Path(config.project_dir), "npx prisma migrate deploy")
        case _:
            return f"Unknown deploy target: {target}"


def _test(root: Path, suite: str, filter_pattern: str | None) -> str:
    match suite:
        case "unit":
            cmd = "npx vitest run"
        case "e2e":
            cmd = "npx playwright test"
        case "all":
            cmd = "npx vitest run && npx playwright test"
        case _:
            return f"Unknown test suite: {suite}"
    if filter_pattern:
        cmd += f" -t '{filter_pattern}'"
    return _shell(root, cmd)


def _resolve(root: Path, path: str | None) -> Path:
    """Resolve a path relative to the project root."""
    if path is None:
        return root
    p = Path(path)
    if p.is_absolute():
        return p
    return root / p
