from pathlib import Path

from .prompt_builder import PromptBuilder
from .skill.executor import SkillExecutor
from .skill.loader import SkillLoader
from .skill.selector import SkillSelector
from .skill.injector import SkillInjector
from .skill.trigger_matcher import SkillTriggerMatcher
from .skill.types import Skill, SkillMatchResult, WorkflowResult
from .tools.registry import ToolRegistry
from .tools.trigger_skill import create_trigger_skill_tool
from .tools.types import ToolContext, ToolResult


def create_skill_system(skills_dir: str, base_system_prompt: str) -> "SkillSystem":
    loader = SkillLoader(skills_dir)
    skills = loader.load_all()
    return SkillSystem(skills, base_system_prompt)


class SkillSystem:
    def __init__(self, skills: list[Skill], base_system_prompt: str):
        self._skills = skills
        self._selector = SkillSelector(skills)
        self._injector = SkillInjector()
        self._trigger_matcher = SkillTriggerMatcher(skills)
        self._executor = SkillExecutor(skills)
        self._prompt_builder = PromptBuilder(self._selector, self._injector, base_system_prompt)
        self._trigger_skill_tool = create_trigger_skill_tool(self._executor)
        self._injector.set_trigger_tool_name(self._trigger_skill_tool.name)

    @property
    def trigger_tool_name(self) -> str:
        return self._trigger_skill_tool.name

    def build_prompt(
        self,
        user_input: str,
        project_type: str,
        include_examples: bool = True,
    ) -> str:
        """根据用户输入和项目类型，构建注入相关 Skill 的系统提示词。"""
        return self._prompt_builder.build(
            user_input=user_input,
            project_type=project_type,
            include_examples=include_examples,
        )

    def match_workflow(self, user_input: str) -> Skill | None:
        """判断用户输入是否命中某个 Workflow Skill。"""
        return self._trigger_matcher.match(user_input)

    def run_workflow(
        self,
        name: str,
        params: dict,
        context: ToolContext,
    ) -> ToolResult:
        """执行指定名称的 Workflow Skill。"""
        return self._executor.run(name, params, context)

    def register_tools(self, registry: ToolRegistry) -> None:
        """将 Skill 相关工具（如 trigger_skill）注册到外部 ToolRegistry。"""
        registry.register(self._trigger_skill_tool)

    def get_tool_definitions(self) -> list[dict]:
        """获取 Skill 相关工具的 LLM 工具定义。"""
        return [{
            "type": "function",
            "function": {
                "name": self._trigger_skill_tool.name,
                "description": self._trigger_skill_tool.description,
                "parameters": self._trigger_skill_tool.parameters,
            },
        }]
