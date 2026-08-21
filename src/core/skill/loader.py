import importlib.util
import re
from pathlib import Path

import frontmatter

from .types import (
    Skill,
    SkillExample,
    SkillInput,
    SkillManifest,
    SkillOutput,
    SkillTrigger,
    SkillWorkflow,
)


class SkillLoader:
    def __init__(self, skills_dir: str):
        self.skills_dir = Path(skills_dir)

    def load_all(self) -> list[Skill]:
        dirs = [
            d for d in self.skills_dir.iterdir()
            if d.is_dir() and (d / "SKILL.md").exists()
        ]
        skills = [self._load_skill(d) for d in dirs]
        return self._resolve_dependencies(skills)

    def _load_skill(self, dir_path: Path) -> Skill:
        skill_file = dir_path / "SKILL.md"
        post = frontmatter.load(str(skill_file))
        data = post.metadata
        content = post.content.strip()

        manifest = SkillManifest(
            name=data.get("name", dir_path.name),
            description=data.get("description", ""),
            version=data.get("version", "1.0.0"),
            tags=data.get("tags", []),
            depends_on=data.get("dependsOn", []),
            examples=data.get("examples", []),
            type=data.get("type", "prompt"),
            entry=data.get("entry"),
            trigger=self._parse_trigger(data.get("trigger")),
            inputs=self._parse_inputs(data.get("inputs", [])),
            outputs=self._parse_outputs(data.get("outputs", [])),
            defaults=data.get("defaults", {}),
        )

        examples = self._load_examples(dir_path, manifest.examples)
        workflow = None

        if manifest.type in ("workflow", "hybrid"):
            if not manifest.entry:
                raise ValueError(f"Skill {manifest.name} is workflow but missing entry")
            workflow = self._load_workflow(dir_path, manifest.entry, manifest.name)

        return Skill(
            name=manifest.name,
            manifest=manifest,
            content=content,
            examples=examples,
            dir_path=str(dir_path),
            workflow=workflow,
        )

    def _load_examples(self, dir_path: Path, example_files: list[str]) -> list[SkillExample]:
        examples = []
        for file in example_files:
            file_path = dir_path / file
            try:
                content = file_path.read_text(encoding="utf-8")
                examples.append(
                    SkillExample(
                        name=file_path.name,
                        file_path=str(file_path),
                        content=content,
                        description=self._extract_description(content),
                    )
                )
            except OSError:
                continue
        return examples

    def _extract_description(self, content: str) -> str | None:
        match = re.search(r"/\*\*\s*([\s\S]*?)\s*\*\*/", content)
        if match:
            return re.sub(r"\s*\*\s?", " ", match.group(1)).strip()
        return None

    def _load_workflow(self, dir_path: Path, entry: str, skill_name: str) -> SkillWorkflow:
        entry_path = dir_path / entry
        module_name = f"skill_workflow_{skill_name}"
        spec = importlib.util.spec_from_file_location(module_name, entry_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load workflow from {entry_path}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        execute = getattr(module, "execute", getattr(module, "default", None))
        if execute is None or not callable(execute):
            raise ValueError(f"Skill workflow entry {entry_path} must export execute function")

        return execute

    def _parse_trigger(self, data) -> SkillTrigger | None:
        if not data:
            return None
        return SkillTrigger(
            keywords=data.get("keywords", []),
            intent=data.get("intent"),
        )

    def _parse_inputs(self, data) -> list[SkillInput]:
        if not data:
            return []
        return [
            SkillInput(
                name=item.get("name", ""),
                type=item.get("type", "string"),
                required=item.get("required", False),
                description=item.get("description", ""),
            )
            for item in data
        ]

    def _parse_outputs(self, data) -> list[SkillOutput]:
        if not data:
            return []
        return [
            SkillOutput(
                type=item.get("type", "text"),
                path=item.get("path"),
                description=item.get("description"),
            )
            for item in data
        ]

    def _resolve_dependencies(self, skills: list[Skill]) -> list[Skill]:
        skill_map = {s.name: s for s in skills}
        resolved = set()
        visiting = set()
        ordered = []

        def visit(skill: Skill):
            if skill.name in resolved:
                return
            if skill.name in visiting:
                raise ValueError(f"Circular skill dependency detected: {skill.name}")
            visiting.add(skill.name)
            for dep in skill.manifest.depends_on:
                dep_skill = skill_map.get(dep)
                if dep_skill:
                    visit(dep_skill)
                else:
                    raise ValueError(f"Skill '{skill.name}' depends on unknown skill '{dep}'")
            visiting.remove(skill.name)
            resolved.add(skill.name)
            ordered.append(skill)

        for skill in skills:
            visit(skill)

        return ordered