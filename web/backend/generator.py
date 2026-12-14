#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generator.py — 随机抽题调度器与正确性自检门禁。
"""

from __future__ import annotations

import math
import random
from typing import Any

from . import templates as tpl
from . import kernel_ext as ke

VALID_SOLIDS = {s["id"] for s in tpl.SOLIDS}
VALID_QTYPES = {q["id"] for q in tpl.QTYPES}
SOLID_GROUPS = {
    "basic": {s["id"] for s in tpl.SOLIDS if s.get("group") == "basic"},
    "advanced": {s["id"] for s in tpl.SOLIDS if s.get("group") == "advanced"},
}


def list_metadata() -> dict[str, Any]:
    return {
        "solids": tpl.SOLIDS,
        "qtypes": tpl.QTYPES,
        "template_count": len(tpl.TEMPLATES),
    }


def _validate_payload(problem: dict[str, Any]) -> None:
    """交付前强制一致性断言，确保图、题、解、答严格同源无误。"""
    ans_tex = problem["answer_latex"]
    steps = problem["steps"]
    assert steps, "解析步骤不能为空"
    assert ans_tex in steps[-1]["content_md"], (
        f"末步骤解析未包含最终答案 {ans_tex}"
    )

    fig = problem["figure"]
    pts = fig["points"]
    assert len(pts) >= 4, "几何体顶点数异常"
    for name, coords in pts.items():
        assert len(coords) == 3, f"点 {name} 坐标维数不为 3"
        assert all(math.isfinite(c) for c in coords), f"点 {name} 含非法浮点值"

    for face in fig["faces"]:
        assert len(face) >= 3, "面顶点数必须大于等于 3"
        for p in face:
            assert p in pts, f"面引用了未知点 {p}"

    for seg in fig["given_segments"]:
        assert len(seg) == 2
        for p in seg:
            assert p in pts, f"线段引用了未知点 {p}"

    for d in fig["dots"]:
        assert d in pts, f"构造点 {d} 不在 points 中"

    for ra in fig["right_angles"]:
        for key in ("v", "a", "b"):
            assert ra[key] in pts, f"直角标记引用了未知点 {ra[key]}"


def _build_solution_markdown(problem: dict[str, Any]) -> str:
    lines = [
        f"### 题目（{problem['solid_label']} · {problem['qtype_label']}）",
        "",
        problem["problem_latex"],
        "",
        f"**答案**：${problem['answer_latex']}$",
        "",
        "### 解析（建系向量法）",
        "",
    ]
    for idx, step in enumerate(problem["steps"], start=1):
        lines.append(f"**第 {idx} 步：{step['title']}**")
        plain_body = ke.strip_latex_to_plain(
            step["content_md"]
            .replace("</p><p>", "\n")
            .replace("<p>", "")
            .replace("</p>", "\n")
        )
        # 保留原始带 LaTeX 的 Markdown 段落更利于后续排版粘贴
        md_body = (
            step["content_md"]
            .replace("</p><p>", "\n\n")
            .replace("<p>", "")
            .replace("</p>", "\n\n")
            .replace("$$", "\n$$\n")
        )
        _ = plain_body
        lines.append(md_body.strip())
        lines.append("")
    return "\n".join(lines).strip()


def generate_problem(
    solid: str = "all",
    qtype: str = "all",
    seed: int | None = None,
) -> dict[str, Any]:
    """按几何体、题型和随机种子生成并校验一道立体几何计算题。"""
    if solid == "all":
        allowed_solids = VALID_SOLIDS
    elif solid in SOLID_GROUPS:
        allowed_solids = SOLID_GROUPS[solid]
    elif solid in VALID_SOLIDS:
        allowed_solids = {solid}
    else:
        raise ValueError(f"不支持的几何体类型: {solid}")

    if qtype != "all" and qtype not in VALID_QTYPES:
        raise ValueError(f"不支持的题型: {qtype}")

    if seed is None:
        seed = random.SystemRandom().randint(100000, 999999)
    seed = int(seed)

    candidates = [
        fn
        for s_id, q_id, fn in tpl.TEMPLATES
        if (s_id in allowed_solids) and (qtype == "all" or q_id == qtype)
    ]
    if not candidates:
        raise ValueError(f"未找到匹配的模板: solid={solid}, qtype={qtype}")

    rng = random.Random(seed)
    ordered = list(candidates)
    rng.shuffle(ordered)

    # 每个候选模板最多重抽 60 次，保证即使遇到较苛刻参数也能快速命中规整答案
    for fn in ordered:
        for _ in range(60):
            prob = fn(rng)
            if prob is not None:
                prob["seed"] = seed
                _validate_payload(prob)
                prob["solution_markdown"] = _build_solution_markdown(prob)
                return prob

    raise RuntimeError(
        f"重抽多次后仍未能生成规整题目: solid={solid}, qtype={qtype}, seed={seed}"
    )
