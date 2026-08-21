from dataclasses import dataclass, field
from typing import Any, Callable, Literal, Optional


ToolResultStatus = Literal["success", "error", "needs_clarification"]


@dataclass
class ToolContext:
    workspace_path: str
    allowed_paths: list[str]
    scene_id: Optional[str] = None
    llm: Any = None
    tools: Any = None
    logger: Any = None


@dataclass
class ToolResult:
    status: ToolResultStatus
    output: Any = None
    error: Optional[str] = None


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    execute: Callable[[Any, ToolContext], Any]
