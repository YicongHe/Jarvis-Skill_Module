from pathlib import Path

from src.core import create_skill_system
from src.core.tools.types import ToolContext


def main():
    base_dir = Path(__file__).parent
    skills_dir = base_dir / "resources" / "skills"
    workspace_dir = base_dir / "tmp_workspace"
    workspace_dir.mkdir(exist_ok=True)

    skill_system = create_skill_system(
        str(skills_dir),
        "你是 Jarvis 空间编程助手。",
    )

    user_input = "高层建筑发生火灾，燃烧面积 200 平方米，灭火强度 0.12，计算需要多少泵车"

    # 示例 1：构建 prompt
    prompt = skill_system.build_prompt(
        user_input=user_input,
        project_type="soonspace",
        include_examples=True,
    )

    print("=== PROMPT ===")
    print(prompt)
    print("=== END PROMPT ===")

    # 示例 2：系统预触发 workflow
    matched = skill_system.match_workflow(user_input)
    if matched:
        print("=== TRIGGERED WORKFLOW ===")
        print(matched.name)

        class FakeTools:
            @staticmethod
            def execute(name: str, params: dict, ctx=None):
                return {"status": "error", "error": f"Unknown tool: {name}"}

        class FakeLogger:
            def info(self, *args, **kwargs):
                print(*args, **kwargs)

        result = skill_system.run_workflow(
            matched.name,
            {"Area": 200, "fire_type": "固体", "floor": 15},
            ToolContext(
                workspace_path=str(workspace_dir),
                allowed_paths=[str(workspace_dir)],
                tools=FakeTools(),
                logger=FakeLogger(),
            ),
        )

        print(result)
        if result.output and hasattr(result.output, "outputs"):
            for item in result.output.outputs:
                if item.type == "text":
                    print("=== WORKFLOW OUTPUT ===")
                    print(item.content)


if __name__ == "__main__":
    main()
