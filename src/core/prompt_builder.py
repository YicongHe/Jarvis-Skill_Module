from .skill.injector import SkillInjector
from .skill.selector import SkillSelector


class PromptBuilder:
    def __init__(
        self,
        selector: SkillSelector,
        injector: SkillInjector,
        base_system_prompt: str,
    ):
        self.selector = selector
        self.injector = injector
        self.base_system_prompt = base_system_prompt

    def build(
        self,
        user_input: str,
        project_type: str,
        include_examples: bool = True,
    ) -> str:
        parts = [self.base_system_prompt]

        matched = self.selector.select(user_input, project_type)
        skill_content = self.injector.inject(
            [m.skill for m in matched], include_examples=include_examples
        )

        if skill_content:
            parts.append(skill_content)

        return "\n\n---\n\n".join(parts)
