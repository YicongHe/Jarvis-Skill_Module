from .types import Skill


class SkillInjector:
    def __init__(self, trigger_tool_name: str = "trigger_skill"):
        self.trigger_tool_name = trigger_tool_name

    def set_trigger_tool_name(self, name: str):
        self.trigger_tool_name = name

    def inject(self, skills: list[Skill], include_examples: bool = True) -> str:
        parts = []
        for skill in skills:
            if skill.manifest.type == "workflow":
                parts.append(self._render_workflow_prompt(skill))
            elif skill.manifest.type == "hybrid":
                parts.append(self._render_hybrid_prompt(skill, include_examples))
            else:
                parts.append(self._render_prompt_skill(skill, include_examples))
        return "\n\n---\n\n".join(parts)

    def _render_prompt_skill(self, skill: Skill, include_examples: bool) -> str:
        parts = [f"## Skill: {skill.name}", skill.content]
        if include_examples and skill.examples:
            parts.append(self._render_examples(skill))
        return "\n\n".join(parts)

    def _render_hybrid_prompt(self, skill: Skill, include_examples: bool) -> str:
        parts = [self._render_workflow_prompt(skill)]
        if skill.content:
            parts.append(skill.content)
        if include_examples and skill.examples:
            parts.append(self._render_examples(skill))
        return "\n\n".join(parts)

    def _render_workflow_prompt(self, skill: Skill) -> str:
        m = skill.manifest
        lines = [
            f"## Workflow Skill: {m.name}",
            m.description,
            "",
            f"触发条件：{' / '.join(m.trigger.keywords) if m.trigger else '无'}",
            f"意图标识：`{m.trigger.intent if m.trigger and m.trigger.intent else m.name}`",
            "",
            "输入参数：",
        ]
        if m.inputs:
            for i in m.inputs:
                req = "（必填）" if i.required else "（可选）"
                lines.append(f"- {i.name}: {i.type}{req} - {i.description}")
        else:
            lines.append("无")

        lines.extend(["", "输出产物："])
        if m.outputs:
            for o in m.outputs:
                path_part = f": {o.path}" if o.path else ""
                lines.append(f"- {o.type}{path_part}")
        else:
            lines.append("无")

        lines.extend([
            "",
            "当用户请求匹配上述触发条件时，不要自行直接处理。请：",
            f'1. 从用户输入中提取所需参数',
            f'2. 调用 `{self.trigger_tool_name}` 工具，传入 skillName="{m.name}" 和参数',
            "3. 等待 workflow 执行结果",
            "4. 根据结果向用户汇报",
        ])
        return "\n".join(lines)

    def _render_examples(self, skill: Skill) -> str:
        parts = ["### 示例"]
        for ex in skill.examples:
            desc = f" - {ex.description}" if ex.description else ""
            parts.append(f"#### {ex.name}{desc}\n```\n{ex.content}\n```")
        return "\n\n".join(parts)