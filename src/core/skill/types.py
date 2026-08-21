from dataclasses import dataclass, field
from typing import Any, Callable, Literal, Optional

SkillType = Literal["prompt", "workflow", "hybrid"]


@dataclass
class SkillTrigger:
    keywords: list[str]
    intent: Optional[str] = None


@dataclass
class SkillInput:
    name: str
    type: str
    required: bool
    description: str


@dataclass
class SkillOutput:
    type: Literal["file", "mockup", "text", "data"]
    path: Optional[str] = None
    description: Optional[str] = None


@dataclass
class SkillManifest:
    name: str
    description: str
    version: str
    tags: list[str] = field(default_factory=list)
    depends_on: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)
    type: SkillType = "prompt"
    entry: Optional[str] = None
    trigger: Optional[SkillTrigger] = None
    inputs: list[SkillInput] = field(default_factory=list)
    outputs: list[SkillOutput] = field(default_factory=list)
    defaults: dict = field(default_factory=dict)


@dataclass
class SkillExample:
    name: str
    file_path: str
    content: str
    description: Optional[str] = None


@dataclass
class WorkflowContext:
    workspace_path: str
    scene_id: Optional[str] = None
    llm: Any = None
    tools: Any = None
    logger: Any = None
    manifest: Optional[SkillManifest] = None


@dataclass
class WorkflowOutput:
    type: Literal["file", "mockup", "text", "data"]
    path: Optional[str] = None
    content: Any = None


@dataclass
class WorkflowResult:
    status: Literal["success", "error", "needs_clarification"]
    summary: str
    outputs: list[WorkflowOutput] = field(default_factory=list)
    clarification_questions: list[str] = field(default_factory=list)


SkillWorkflow = Callable[[WorkflowContext, Any], Any]


@dataclass
class Skill:
    name: str
    manifest: SkillManifest
    content: str
    examples: list[SkillExample] = field(default_factory=list)
    dir_path: str = ""
    workflow: Optional[SkillWorkflow] = None


@dataclass
class SkillMatchResult:
    skill: Skill
    relevance: float
    reason: str
