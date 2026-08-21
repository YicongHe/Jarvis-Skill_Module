import math

from src.core.skill.types import WorkflowContext, WorkflowOutput, WorkflowResult


def resolve_q(params: dict, ctx: WorkflowContext) -> tuple[float | None, str]:
    """解析灭火强度 q，支持用户直接指定或按火灾类型推导。映射表从 manifest.defaults 读取。"""
    if "q" in params:
        return params["q"], "用户指定"

    fire_type = params.get("fire_type")
    if fire_type:
        fire_type_q = (ctx.manifest.defaults or {}).get("fire_type_q", {})
        q = fire_type_q.get(str(fire_type).lower())
        if q is not None:
            return q, f"按火灾类型 '{fire_type}' 默认取值"
        return None, "未知火灾类型"

    return None, "未提供"


def resolve_eta(params: dict, ctx: WorkflowContext) -> tuple[float | None, str]:
    """解析折减系数 eta，支持用户直接指定或按楼层推导。映射表从 manifest.defaults 读取。"""
    if "eta" in params:
        return params["eta"], "用户指定"

    floor = params.get("floor")
    if floor is not None:
        try:
            f = int(floor)
        except (ValueError, TypeError):
            return None, "楼层格式错误"
        floor_eta = (ctx.manifest.defaults or {}).get("floor_eta", {})
        for key, value in floor_eta.items():
            if key.endswith("+"):
                if f >= int(key[:-1]):
                    return value, f"按楼层 {f} 默认取值"
            elif "-" in key:
                low, high = key.split("-")
                if int(low) <= f <= int(high):
                    return value, f"按楼层 {f} 默认取值"
        return None, "楼层超出映射范围"

    return (ctx.manifest.defaults or {}).get("default_eta", 0.8), "默认"


def execute(ctx: WorkflowContext, params: dict) -> WorkflowResult:
    area = params.get("Area")
    q, q_note = resolve_q(params, ctx)
    eta, eta_note = resolve_eta(params, ctx)
    q_pump = params.get("Q_single_pump", 50)

    missing = []
    if area is None:
        missing.append("燃烧面积 Area（单位：m²）")
    if q is None:
        missing.append(
            "灭火强度 q（单位：L/s/m²），或提供火灾类型（如：固体、油类、危险化学品）"
        )

    if missing:
        return WorkflowResult(
            status="needs_clarification",
            summary="缺少必需参数，无法计算水力供给平衡",
            clarification_questions=missing,
        )

    try:
        area = float(area)
        q = float(q)
        q_pump = float(q_pump)
        eta = float(eta)
    except (ValueError, TypeError):
        return WorkflowResult(
            status="error",
            summary="参数格式错误，Area、q、Q_single_pump、eta 必须是数字",
        )

    if area <= 0 or q <= 0 or q_pump <= 0 or eta <= 0 or eta > 1:
        return WorkflowResult(
            status="error",
            summary="参数范围错误：Area、q、Q_single_pump 必须大于 0，eta 必须在 0~1 之间",
        )

    q_required = area * q
    q_effective = q_pump * eta
    n_pump = math.ceil(q_required / q_effective)
    supply = n_pump * q_effective

    q_pump_note = "用户指定" if "Q_single_pump" in params else "默认"

    output_text = f"""【水力供给平衡计算结果】

输入参数：
- 燃烧面积 Area = {area} m²
- 灭火强度 q = {q} L/s/m²（{q_note}）
- 单泵额定流量 Q_single_pump = {q_pump} L/s（{q_pump_note}）
- 折减系数 η = {eta}（{eta_note}）

计算过程：
1. 火场总需水量 Q_required = {area} × {q} = {q_required} L/s
2. 单泵有效供水量 Q_effective = {q_pump} × {eta} = {q_effective} L/s
3. 所需泵车数量 N_pump = {q_required} ÷ {q_effective} = {n_pump}（向上取整）

结论：
- 建议派遣泵车数量：{n_pump} 台
- 供给校验：{n_pump} 台 × {q_effective} L/s = {supply} L/s ≥ {q_required} L/s（需求）✓
"""

    return WorkflowResult(
        status="success",
        summary=f"建议派遣 {n_pump} 台泵车",
        outputs=[WorkflowOutput(type="text", content=output_text)],
    )
