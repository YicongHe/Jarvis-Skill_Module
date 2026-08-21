import os
import shutil
from pathlib import Path

from .types import Tool, ToolContext, ToolResult


def _is_path_allowed(target: Path, allowed: list[str]) -> bool:
    resolved = target.resolve()
    return any(resolved.is_relative_to(Path(a).resolve()) for a in allowed)


def _read_file(params: dict, ctx: ToolContext) -> ToolResult:
    target = Path(params["file_path"]).resolve()
    if not _is_path_allowed(target, ctx.allowed_paths):
        return ToolResult(status="error", error=f"Path not allowed: {target}")
    try:
        content = target.read_text(encoding="utf-8")
        lines = content.splitlines()
        offset = params.get("offset", 0)
        limit = params.get("limit")
        if offset or limit is not None:
            sliced = lines[offset:offset + limit if limit else None]
            content = "\n".join(sliced)
        return ToolResult(status="success", output=content)
    except Exception as e:
        return ToolResult(status="error", error=str(e))


def _write_file(params: dict, ctx: ToolContext) -> ToolResult:
    target = Path(params["file_path"]).resolve()
    if not _is_path_allowed(target, ctx.allowed_paths):
        return ToolResult(status="error", error=f"Path not allowed: {target}")

    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists():
        backup = Path(f"{target}.backup.{int(__import__('time').time() * 1000)}")
        shutil.copy2(target, backup)

    try:
        target.write_text(params["content"], encoding="utf-8")
        return ToolResult(status="success", output={"written": str(target)})
    except Exception as e:
        return ToolResult(status="error", error=str(e))


read_file_tool = Tool(
    name="read_file",
    description="读取项目中的文件内容。",
    parameters={
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "文件绝对路径"},
            "limit": {"type": "number", "description": "最多读取行数"},
            "offset": {"type": "number", "description": "起始行号"},
        },
        "required": ["file_path"],
    },
    execute=_read_file,
)

write_file_tool = Tool(
    name="write_file",
    description="创建或覆盖文件。会先备份已存在的文件。",
    parameters={
        "type": "object",
        "properties": {
            "file_path": {"type": "string"},
            "content": {"type": "string"},
        },
        "required": ["file_path", "content"],
    },
    execute=_write_file,
)
