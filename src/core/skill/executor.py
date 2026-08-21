from .types import Skill, WorkflowContext, WorkflowResult
from ..tools.types import ToolContext, ToolResult


class SkillExecutor:
    def __init__(self, skills: list[Skill]):
        self.skills = {s.name: s for s in skills}

    def run(self, skill_name: str, params, ctx: ToolContext) -> ToolResult:
        skill = self.skills.get(skill_name)
        if not skill:
            return ToolResult(status="error", error=f"Skill not found: {skill_name}")

        if not skill.workflow:
            return ToolResult(status="error", error=f"Skill {skill_name} has no workflow entry")

        workflow_ctx = WorkflowContext(
            workspace_path=ctx.workspace_path,
            scene_id=ctx.scene_id,
            llm=ctx.llm,
            tools=ctx.tools,
            logger=ctx.logger,
            manifest=skill.manifest,
        )

        try:
            result = skill.workflow(workflow_ctx, params)
            if not isinstance(result, WorkflowResult):
                result = WorkflowResult(status="success", summary=str(result))

            return ToolResult(
                status=result.status,
                output=result,
            )
        except Exception as e:
            return ToolResult(status="error", error=str(e))
