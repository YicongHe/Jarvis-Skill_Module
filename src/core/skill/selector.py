import re
from .types import Skill, SkillMatchResult


class SkillSelector:
    def __init__(self, skills: list[Skill]):
        self.skills = skills

    def select(self, user_input: str, project_type: str, active_tags: list[str] | None = None) -> list[SkillMatchResult]:
        active_tags = active_tags or []
        results = [
            SkillMatchResult(
                skill=skill,
                relevance=self._score(skill, user_input, project_type, active_tags),
                reason=self._build_reason(skill, project_type, active_tags),
            )
            for skill in self.skills
        ]
        return [r for r in results if r.relevance > 0]

    def _score(self, skill: Skill, user_input: str, project_type: str, active_tags: list[str]) -> float:
        score = 0.0

        if project_type in skill.manifest.tags:
            score += 0.5

        for tag in active_tags:
            if tag in skill.manifest.tags:
                score += 0.3

        keywords = self._extract_keywords(user_input)

        # 匹配 skill 正文和描述
        content = f"{skill.manifest.description} {skill.content}".lower()
        for kw in keywords:
            if kw in content:
                score += 0.2

        # 匹配 workflow 的 trigger keywords
        if skill.manifest.trigger:
            for kw in skill.manifest.trigger.keywords:
                if kw.lower() in user_input.lower():
                    score += 0.6

        return min(score, 1.0)

    def _extract_keywords(self, input_text: str) -> list[str]:
        cleaned = re.sub(r"[，。！？、；]", " ", input_text.lower())
        return [w for w in cleaned.split() if len(w) > 1]

    def _build_reason(self, skill: Skill, project_type: str, active_tags: list[str]) -> str:
        matched = [t for t in skill.manifest.tags if t == project_type or t in active_tags]
        return f"匹配标签: {', '.join(matched)}"
