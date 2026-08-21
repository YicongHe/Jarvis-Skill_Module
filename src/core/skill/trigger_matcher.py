from .types import Skill


class SkillTriggerMatcher:
    def __init__(self, skills: list[Skill]):
        self.skills = skills

    def match(self, user_input: str) -> Skill | None:
        lower = user_input.lower()
        best_match = None
        best_score = 0.0

        for skill in self.skills:
            if skill.manifest.type == "prompt":
                continue
            trigger = skill.manifest.trigger
            if not trigger:
                continue

            score = self._score(trigger, lower)
            if score > best_score:
                best_score = score
                best_match = skill

        return best_match

    def _score(self, trigger, user_input_lower: str) -> float:
        score = 0.0
        for kw in trigger.keywords:
            kw_lower = kw.lower()
            if kw_lower == user_input_lower:
                score = max(score, 1.0)
            elif kw_lower in user_input_lower:
                score = max(score, 0.7)
        if trigger.intent and trigger.intent.lower() in user_input_lower:
            score = max(score, 0.5)
        return score
