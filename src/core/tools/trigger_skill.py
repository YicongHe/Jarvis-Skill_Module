from .types import Tool, ToolContext, ToolResult
from ..skill.executor import SkillExecutor


def create_trigger_skill_tool(executor: SkillExecutor) -> Tool:
    def _execute(params: dict, ctx: ToolContext) -> ToolResult:
        return executor.run(params.get("skillName", ""), params.get("params", {}), ctx)

    return Tool(
        name="trigger_skill",
        description="触发一个 workflow 类型的 skill 执行。仅在 SKILL.md 中声明了 workflow 时使用。",
        parameters={
            "type": "object",
            "properties": {
                "skillName": {"type": "string", "description": "Skill 名称"},
                "params": {"type": "object", "description": "Skill 声明的输入参数"},
            },
            "required": ["skillName"],
        },
        execute=_execute,
    )
