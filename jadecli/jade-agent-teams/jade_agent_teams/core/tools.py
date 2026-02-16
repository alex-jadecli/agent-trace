"""
Shared tool definitions for all 6 agents.

These are the Anthropic tool-use function schemas that get passed to
every variant runner. Each agent gets the full toolset; the system prompt
steers which tools it actually invokes.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Tool schemas (Anthropic tool-use format)
# ---------------------------------------------------------------------------

TOOL_READ_FILE = {
    "name": "read_file",
    "description": "Read the contents of a file at the given path.",
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or project-relative file path.",
            },
        },
        "required": ["path"],
    },
}

TOOL_WRITE_FILE = {
    "name": "write_file",
    "description": "Write content to a file, creating directories as needed.",
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or project-relative file path.",
            },
            "content": {
                "type": "string",
                "description": "Full file content to write.",
            },
        },
        "required": ["path", "content"],
    },
}

TOOL_EDIT_FILE = {
    "name": "edit_file",
    "description": "Replace an exact string in a file with a new string.",
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "File path to edit.",
            },
            "old_string": {
                "type": "string",
                "description": "Exact text to find and replace.",
            },
            "new_string": {
                "type": "string",
                "description": "Replacement text.",
            },
        },
        "required": ["path", "old_string", "new_string"],
    },
}

TOOL_SHELL = {
    "name": "shell",
    "description": "Execute a shell command and return stdout/stderr.",
    "input_schema": {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "Shell command to execute.",
            },
            "working_dir": {
                "type": "string",
                "description": "Working directory (defaults to project root).",
            },
        },
        "required": ["command"],
    },
}

TOOL_SEARCH = {
    "name": "search",
    "description": "Search for files or content using glob/regex patterns.",
    "input_schema": {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "Glob pattern for file names or regex for content.",
            },
            "mode": {
                "type": "string",
                "enum": ["files", "content"],
                "description": "'files' to match paths, 'content' to grep inside files.",
            },
            "path": {
                "type": "string",
                "description": "Directory to search in (defaults to project root).",
            },
        },
        "required": ["pattern"],
    },
}

TOOL_GIT = {
    "name": "git",
    "description": "Run a git command in the project repo.",
    "input_schema": {
        "type": "object",
        "properties": {
            "args": {
                "type": "string",
                "description": "Arguments to pass to git (e.g. 'status', 'diff HEAD').",
            },
        },
        "required": ["args"],
    },
}

TOOL_DEPLOY = {
    "name": "deploy",
    "description": "Trigger a deployment action (Vercel preview, Neon branch, etc.).",
    "input_schema": {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "enum": ["vercel-preview", "vercel-production", "neon-branch", "neon-migrate"],
                "description": "Deployment target.",
            },
            "branch": {
                "type": "string",
                "description": "Git branch name (for preview deploys / Neon branches).",
            },
        },
        "required": ["target"],
    },
}

TOOL_TEST = {
    "name": "test",
    "description": "Run the project test suite (Vitest, Playwright, or both).",
    "input_schema": {
        "type": "object",
        "properties": {
            "suite": {
                "type": "string",
                "enum": ["unit", "e2e", "all"],
                "description": "Which test suite to run.",
            },
            "filter": {
                "type": "string",
                "description": "Test name filter pattern.",
            },
        },
        "required": ["suite"],
    },
}

# ---------------------------------------------------------------------------
# All tools (passed to every agent)
# ---------------------------------------------------------------------------

ALL_TOOLS: list[dict] = [
    TOOL_READ_FILE,
    TOOL_WRITE_FILE,
    TOOL_EDIT_FILE,
    TOOL_SHELL,
    TOOL_SEARCH,
    TOOL_GIT,
    TOOL_DEPLOY,
    TOOL_TEST,
]


def tools_for_variant(variant: str) -> list[dict]:
    """
    Return the tool list for a given variant.

    All variants share the same tools today. This hook exists so we can
    add variant-specific tools later (e.g. iterm2 pane control for CLI).
    """
    return list(ALL_TOOLS)
