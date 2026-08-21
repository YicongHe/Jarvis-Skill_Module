import re
from pathlib import Path

from src.core.skill.types import WorkflowContext, WorkflowResult, WorkflowOutput


def execute(ctx: WorkflowContext, params: dict) -> WorkflowResult:
    workspace_path = Path(ctx.workspace_path)
    tools = ctx.tools
    logger = ctx.logger

    logger.info("device-panel-workflow start", params)

    schema_result = tools.execute("ustudio_listSceneTwinsDefinitions", {}, ctx)
    if schema_result["status"] == "error":
        return WorkflowResult(
            status="error",
            summary="无法获取场景本体定义",
        )

    definitions = schema_result["output"]
    structural_types = {"Space", "Wall", "Window", "Door", "Floor", "Building", "Story"}

    focus_types = params.get("focusTypes") or [
        d["identifier"]
        for d in definitions
        if d["identifier"] not in structural_types
    ]

    mockup_path = workspace_path / "mockup.html"
    mockup_path.parent.mkdir(parents=True, exist_ok=True)
    mockup_path.write_text(generate_mockup(focus_types, definitions), encoding="utf-8")

    return WorkflowResult(
        status="needs_clarification",
        summary=f"已生成效果图 mockup.html，展示了 {', '.join(focus_types)} 类设备。请用户确认后再生成真实代码。",
        outputs=[WorkflowOutput(type="mockup", path="mockup.html")],
        clarification_questions=[
            "效果图已生成，是否确认接真实数据？",
            "如需调整展示字段或设备类型，请告诉我。",
        ],
    )


def generate_mockup(focus_types: list, definitions: list) -> str:
    rows = ""
    for type_ in focus_types:
        definition = next((d for d in definitions if d["identifier"] == type_), None)
        name = definition["name"] if definition else type_
        rows += f"<tr><td>{name}</td><td>--</td><td>正常</td></tr>\n"

    return f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ background: #0d1722; color: #d8e4ef; font-family: system-ui, "PingFang SC", sans-serif; padding: 20px; }}
    .panel {{ background: rgba(19,30,43,.96); border: 1px solid rgba(140,175,205,.18); border-radius: 10px; padding: 16px; max-width: 480px; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; color: #f2762e; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid rgba(140,175,205,.18); }}
    th {{ color: #7e93a7; }}
  </style>
</head>
<body>
  <div class="panel">
    <h2>设备总览</h2>
    <table>
      <tr><th>类型</th><th>数量</th><th>状态</th></tr>
      {rows}
    </table>
  </div>
</body>
</html>"""
