# Skill 模块实现逻辑说明

## 1. 模块定位

Skill 模块是 Jarvis 系统的"领域知识层"，负责：

- 加载并管理 `resources/skills/` 目录下的 Skill
- 根据用户输入选择相关 Skill 并注入到 LLM Prompt 中
- 识别并执行 Workflow Skill
- 对外提供统一的 `SkillSystem` 接口

Skill 模块本身不直接处理用户输入、不调用 LLM、不展示 UI，它是一个被上层调用的 Python 包。

---

## 2. Skill 的两种形态

### 2.1 Prompt Skill

只包含 `SKILL.md`，里面是静态知识。

例如 `spatial-design`：

```markdown
---
name: spatial-design
description: 空间应用的视觉与交互设计规范
tags: [spatial, design, ui]
type: prompt
---

# 空间应用设计规范
所有生成的空间应用遵循统一的"深色指挥屏"视觉语言...
```

**作用**：被注入到系统提示词中，让 LLM 知道设计规范。

### 2.2 Workflow Skill

包含 `SKILL.md` 和可执行脚本 `workflow/index.py`。

例如 `water-balance-calc`：

```text
resources/skills/water-balance-calc/
├── SKILL.md          # frontmatter + 完整提示词
└── workflow/
    └── index.py      # 实际执行计算的 Python 脚本
```

**作用**：
- `SKILL.md` 让 LLM 知道什么时候该调用、需要什么参数、输出什么格式
- `workflow/index.py` 做精确的数值计算和参数校验

---

## 3. 核心模块与接口

### 3.1 对外暴露的接口

`SkillSystem` 提供四个方法：

| 方法 | 作用 |
|------|------|
| `build_prompt(user_input, project_type)` | 构建注入相关 Skill 的系统提示词 |
| `match_workflow(user_input)` | 判断用户输入是否命中某个 Workflow Skill |
| `run_workflow(name, params, context)` | 执行指定 Workflow Skill |
| `register_tools(registry)` | 将 `trigger_skill` 工具注册到外部工具注册表 |

### 3.2 内部模块

```text
src/core/skill/
├── loader.py           # 扫描并加载 Skill
├── selector.py         # 根据用户输入选择相关 Skill
├── injector.py         # 将 Skill 内容渲染为 Prompt 文本
├── trigger_matcher.py  # 判断是否命中 Workflow Skill
├── executor.py         # 执行 Workflow Skill 脚本
└── types.py            # 类型定义
```

---

## 4. 完整流程示例

以用户提问为例：

> **用户输入**："高层建筑 15 层发生火灾，燃烧面积约 200 m²，灭火强度取 0.12 L/s/m²，使用额定流量 50 L/s 的主战泵车。"

### 4.1 系统启动时加载 Skill

```python
from src.core import create_skill_system

skill_system = create_skill_system(
    skills_dir="resources/skills",
    base_system_prompt="你是 Jarvis 空间编程助手。",
)
```

`SkillLoader` 会扫描 `resources/skills/` 目录，读取每个子目录下的 `SKILL.md`，解析 frontmatter 和正文。

对于 `water-balance-calc`：

```python
Skill(
    name="water-balance-calc",
    manifest={
        type: "hybrid",
        tags: ["firefighting", "calculation", "workflow"],
        trigger={
            keywords: ["水力供给", "泵车", "火灾", "消防车辆", "水力平衡", "派遣"],
            intent: "water_balance_calc",
        },
        inputs: [...],
        outputs: [...],
    },
    content="# 消防车辆派遣 · 水力供给平衡计算 Agent...",
    workflow=<加载的 index.py execute 函数>,
)
```

### 4.2 LLM 如何意识到要用这个 Skill

上层调用：

```python
prompt = skill_system.build_prompt(
    user_input="高层建筑 15 层发生火灾...",
    project_type="soonspace",
)
```

`SkillSelector` 会计算每个 Skill 的相关度：

- `project_type="soonspace"` 匹配 `water-balance-calc` 的 tags 吗？不完全匹配，但
- 用户输入中包含"火灾"、"泵车"等关键词
- `water-balance-calc` 的 trigger.keywords 命中了

所以 `water-balance-calc` 被选中。

`SkillInjector` 会把它渲染进 prompt。因为是 `hybrid` 类型，所以同时注入：

1. **Workflow 触发说明**：告诉 LLM 什么时候调用、参数是什么
2. **完整提示词内容**：告诉 LLM 计算规则、参数默认值、输出格式

注入后的 prompt 类似：

```markdown
你是 Jarvis 空间编程助手。

---

## Workflow Skill: water-balance-calc
消防车辆派遣水力供给平衡计算...

触发条件：水力供给 / 泵车 / 火灾 / 消防车辆 / 水力平衡 / 派遣
意图标识：`water_balance_calc`

输入参数：
- Area: number（必填） - 燃烧面积，单位 m²
- q: number（必填） - 灭火强度，单位 L/s/m²
- Q_single_pump: number（可选） - 单台泵车额定流量，默认 50
- eta: number（可选） - 高层供水折减系数，默认 0.8

当用户请求匹配上述触发条件时，不要自行直接处理。请：
1. 从用户输入中提取所需参数
2. 调用 `trigger_skill` 工具，传入 skillName="water-balance-calc" 和参数
3. 等待 workflow 执行结果
4. 根据结果向用户汇报

# 消防车辆派遣 · 水力供给平衡计算 Agent
你是一名专业的消防车辆派遣计算助手...
（完整提示词内容）
```

LLM 拿到这个 prompt 后，就知道：

- 用户问的是水力供给平衡计算
- 需要从输入中提取 `Area`、`q` 等参数
- 参数齐了要调用 `trigger_skill` 工具

### 4.3 参数如何提取

LLM 根据 SKILL.md 中的知识理解用户输入：

| 用户输入中的信息 | 提取参数 |
|-----------------|---------|
| "燃烧面积约 200 m²" | `Area = 200` |
| "灭火强度取 0.12 L/s/m²" | `q = 0.12` |
| "额定流量 50 L/s" | `Q_single_pump = 50` |
| "高层建筑 15 层" | 可用于推导 `eta`，或直接作为补充信息 |

LLM 构造工具调用：

```json
{
  "skillName": "water-balance-calc",
  "params": {
    "Area": 200,
    "q": 0.12,
    "Q_single_pump": 50,
    "eta": 0.8
  }
}
```

### 4.4 trigger_skill 如何执行脚本

上层工具框架调用：

```python
result = skill_system.run_workflow(
    name="water-balance-calc",
    params={"Area": 200, "q": 0.12, "Q_single_pump": 50, "eta": 0.8},
    context=ToolContext(...),
)
```

`SkillExecutor` 会：

1. 根据 `name` 找到 `water-balance-calc` Skill
2. 构造 `WorkflowContext`（包含 workspace_path、tools、logger 等）
3. 调用 `skill.workflow(workflow_ctx, params)`，即执行 `workflow/index.py` 中的 `execute` 函数

`workflow/index.py` 内部：

```python
def execute(ctx, params):
    area = params.get("Area")
    q, q_note = resolve_q(params)       # 用户指定或按火灾类型推导
    eta, eta_note = resolve_eta(params) # 用户指定或按楼层推导
    q_pump = params.get("Q_single_pump", 50)

    # 参数校验
    if area is None or q is None:
        return WorkflowResult(
            status="needs_clarification",
            clarification_questions=[...]
        )

    # 精确计算
    q_required = area * q
    q_effective = q_pump * eta
    n_pump = math.ceil(q_required / q_effective)

    # 返回格式化结果
    return WorkflowResult(
        status="success",
        summary=f"建议派遣 {n_pump} 台泵车",
        outputs=[WorkflowOutput(type="text", content=output_text)],
    )
```

### 4.5 结果返回给谁

`run_workflow` 返回一个 `ToolResult`：

```python
ToolResult(
    status="success",
    output=WorkflowResult(
        status="success",
        summary="建议派遣 1 台泵车",
        outputs=[
            WorkflowOutput(
                type="text",
                content="""【水力供给平衡计算结果】

输入参数：
- 燃烧面积 Area = 200.0 m²
- 灭火强度 q = 0.12 L/s/m²（用户指定）
- 单泵额定流量 Q_single_pump = 50.0 L/s（用户指定）
- 折减系数 η = 0.8（用户指定）

计算过程：
1. 火场总需水量 Q_required = 200.0 × 0.12 = 24.0 L/s
2. 单泵有效供水量 Q_effective = 50.0 × 0.8 = 40.0 L/s
3. 所需泵车数量 N_pump = 24.0 ÷ 40.0 = 1（向上取整）

结论：
- 建议派遣泵车数量：1 台
- 供给校验：1 台 × 40.0 L/s = 40.0 L/s ≥ 24.0 L/s（需求）✓
"""
            )
        ],
    ),
)
```

这个结果返回给**上层的 Orchestrator / 工具调用框架**，由它决定：

- 如果 `status == "success"`：把 `outputs[0].content` 展示给用户
- 如果 `status == "needs_clarification"`：把 `clarification_questions` 展示给用户，等待补充参数
- 如果 `status == "error"`：展示错误信息

---

## 5. 如果参数不全怎么办

假设用户只说：

> **用户输入**："高层建筑发生火灾，需要几台泵车？"

LLM 读了 SKILL.md 后知道：

- 需要 `Area` 和 `q`
- 用户没提供燃烧面积和灭火强度
- 不得编造参数

所以 LLM 不会调用 `trigger_skill`，而是直接追问用户：

> "请提供燃烧面积 Area（单位：m²），以及灭火强度 q（单位：L/s/m²）或火灾类型。"

如果 LLM 违规直接调用了 `trigger_skill` 但参数不全，workflow 脚本会兜底：

```python
WorkflowResult(
    status="needs_clarification",
    summary="缺少必需参数，无法计算水力供给平衡",
    clarification_questions=[
        "燃烧面积 Area（单位：m²）",
        "灭火强度 q（单位：L/s/m²），或提供火灾类型（如：固体、油类、危险化学品）",
    ],
)
```

---

## 6. 关键设计原则

1. **静态知识走 Skill.md，动态计算走 workflow 脚本**
   - LLM 从 markdown 学习规则
   - Python 脚本做精确计算

2. **LLM 负责理解意图和提取参数，脚本负责执行**
   - 自然语言理解是 LLM 的强项
   - 数值计算和格式统一是代码的强项

3. **脚本必须有兜底校验**
   - 缺参返回 `needs_clarification`
   - 格式错误返回 `error`
   - 范围错误返回 `error`

4. **Skill 模块对外只暴露稳定接口**
   - 上层不需要知道 `SkillLoader`、`SkillSelector` 等内部实现
   - 通过 `SkillSystem` 的四个方法交互

---

## 7. 总结

整个流程可以概括为：

```
用户自然语言输入
    ↓
SkillSystem.build_prompt() → 注入相关 Skill 知识
    ↓
LLM 读取 Prompt，理解意图，提取参数
    ↓
LLM 调用 trigger_skill(skillName, params)
    ↓
SkillSystem.run_workflow() → 执行 workflow/index.py
    ↓
脚本精确计算，返回 ToolResult
    ↓
上层展示结果或继续追问用户
```

Skill 模块的核心价值：把领域知识（Skill.md）和可执行能力（workflow 脚本）标准化、插件化，让 LLM 知道何时用、如何用，同时让代码保证计算准确和输出统一。
