#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
templates.py — 覆盖 6 种高频多面体 × 5 类计算题型的参数化出题与建系法解析模板库。

所有数值、坐标、向量、法向量与最终答案均由 SymPy 精确推导，
并经过非退化校验与 geometry_kernel.is_clean 规整度过滤。
"""

from __future__ import annotations

import random
from typing import Callable

import sympy as sp

from . import kernel_ext as ke

gk = ke.gk

SOLIDS = [
    {"id": "cube", "label": "正方体", "short": "ABCD-A₁B₁C₁D₁", "group": "basic"},
    {"id": "cuboid", "label": "长方体", "short": "ABCD-A₁B₁C₁D₁", "group": "basic"},
    {"id": "regular_quad_pyramid", "label": "正四棱锥", "short": "P-ABCD", "group": "basic"},
    {"id": "regular_tetrahedron", "label": "正四面体", "short": "P-ABC", "group": "basic"},
    {"id": "right_tri_prism", "label": "直三棱柱 / 正三棱柱", "short": "ABC-A₁B₁C₁", "group": "basic"},
    {"id": "right_quad_pyramid", "label": "直四棱锥 (PA⊥底面)", "short": "P-ABCD", "group": "basic"},
    {"id": "rhombus_prism", "label": "菱形底斜四棱柱", "short": "ABCD-A₁B₁C₁D₁", "group": "advanced"},
    {"id": "trapezoid_prism", "label": "直角梯形直四棱柱", "short": "ABCD-A₁B₁C₁D₁", "group": "advanced"},
    {"id": "rhombus_pyramid", "label": "菱形底四棱锥 (侧面⊥底面)", "short": "P-ABCD", "group": "advanced"},
    {"id": "trapezoid_pyramid", "label": "直角梯形四棱锥 (侧面⊥底面)", "short": "P-ABCD", "group": "advanced"},
    {"id": "regular_quad_frustum", "label": "正四棱台", "short": "ABCD-A₁B₁C₁D₁", "group": "advanced"},
    {"id": "regular_tri_frustum", "label": "正三棱台", "short": "ABC-A₁B₁C₁", "group": "advanced"},
]

QTYPES = [
    {"id": "line_plane_angle", "label": "线面角"},
    {"id": "dihedral", "label": "二面角"},
    {"id": "line_line_angle", "label": "异面直线夹角"},
    {"id": "point_plane_distance", "label": "点到平面距离"},
    {"id": "volume", "label": "几何体体积"},
]

SOLID_LABELS = {s["id"]: s["label"] for s in SOLIDS}
QTYPE_LABELS = {q["id"]: q["label"] for q in QTYPES}


def _pt_tex(name: str) -> str:
    return ke.tex_pt_name(name)


def _vec_tex(a: str, b: str) -> str:
    return rf"\overrightarrow{{{_pt_tex(a)}{_pt_tex(b)}}}"


def _plane_tex(pts3: tuple[str, str, str]) -> str:
    return "".join(_pt_tex(p) for p in pts3)


def _norm_tex(v: sp.Matrix) -> str:
    return gk.tex(v.norm())


def _dedup_segments(segs: list[list[str]]) -> list[list[str]]:
    seen = set()
    out = []
    for a, b in segs:
        if a == b:
            continue
        key = tuple(sorted((a, b)))
        if key not in seen:
            seen.add(key)
            out.append([a, b])
    return out


def _build_constructions_step(pts: dict, constructions: list[dict]) -> str:
    """生成构造点坐标的 LaTeX 推导片段。"""
    if not constructions:
        return ""
    lines = []
    for c in constructions:
        name = c["name"]
        a, b = c["of"]
        num, den = c["ratio"]
        nt, at, bt = _pt_tex(name), _pt_tex(a), _pt_tex(b)
        if num == 1 and den == 2:
            lines.append(
                rf"<p>因为 ${nt}$ 为线段 ${at}{bt}$ 的中点，由中点坐标公式得：</p>"
                rf"$${nt} = \frac{{{at} + {bt}}}{{2}} = {gk.tex_vec(pts[name])}$$"
            )
        else:
            frac = rf"\frac{{{num}}}{{{den}}}"
            vec_ab = _vec_tex(a, b)
            diff = pts[b] - pts[a]
            lines.append(
                rf"<p>因为 ${nt}$ 满足 $\overrightarrow{{{at}{nt}}} = {frac}{vec_ab}$，且 ${vec_ab} = {gk.tex_vec(diff)}$，所以：</p>"
                rf"$${nt} = {at} + {frac}{vec_ab} = {gk.tex_vec(pts[name])}$$"
            )
    return "".join(lines)


def _plane_normal_derivation(pts: dict, plane_pts: tuple[str, str, str], vec_symbol: str = r"\vec{n}") -> tuple[sp.Matrix, str]:
    """用 SymPy 求平面三点法向量并化简，同时构造标准建系法推导文字。"""
    p0, p1, p2 = plane_pts
    u = sp.Matrix([sp.simplify(c) for c in (pts[p1] - pts[p0])])
    w = sp.Matrix([sp.simplify(c) for c in (pts[p2] - pts[p0])])
    n_raw = gk.normal_from_points(pts[p0], pts[p1], pts[p2])
    n_s = gk.simplify_vec(n_raw)
    if n_s.norm() == 0:
        return n_s, ""
    plane_name = _plane_tex(plane_pts)
    n_t = gk.tex_vec(n_s)
    text = (
        rf"<p>在平面 ${plane_name}$ 内取两条相交直线方向向量：</p>"
        rf"$${_vec_tex(p0, p1)} = {gk.tex_vec(u)}, \quad {_vec_tex(p0, p2)} = {gk.tex_vec(w)}$$"
        rf"<p>设平面 ${plane_name}$ 的法向量为 ${vec_symbol} = (x, y, z)$，则由 "
        rf"${vec_symbol} \cdot {_vec_tex(p0, p1)} = 0$ 且 ${vec_symbol} \cdot {_vec_tex(p0, p2)} = 0$，"
        rf"可取一组整系数法向量（或最简方向向量）：</p>"
        rf"$${vec_symbol} = {n_t}$$"
    )
    return n_s, text


def _pick_construction(
    rng: random.Random,
    pts: dict,
    name: str,
    p1: str,
    p2: str,
    allow_trisect: bool = True,
) -> tuple[dict, str]:
    """随机抽取中点或三等分点构造。"""
    choices = [(1, 2)]
    if allow_trisect:
        choices.extend([(1, 3), (2, 3)])
    num, den = rng.choice(choices)
    pts[name] = ke.lerp_point(pts[p1], pts[p2], num, den)
    nt, at, bt = _pt_tex(name), _pt_tex(p1), _pt_tex(p2)
    if (num, den) == (1, 2):
        desc = f"${nt}$ 为 ${at}{bt}$ 的中点"
    else:
        desc = rf"${nt}$ 为线段 ${at}{bt}$ 上靠近 ${at}$ 的三等分点（即 ${at}{nt} = \frac{{1}}{{3}}{at}{bt}$）" if num == 1 else rf"${nt}$ 为线段 ${at}{bt}$ 上靠近 ${bt}$ 的三等分点（即 ${at}{nt} = \frac{{2}}{{3}}{at}{bt}$）"
    return {"name": name, "of": [p1, p2], "ratio": (num, den)}, desc


def _make_figure(
    pts: dict,
    display_keys: list[str],
    faces: list[list[str]],
    given_segments: list[list[str]],
    dots: list[str],
    right_angles: list[dict],
    default_camera: dict[str, float],
) -> dict:
    return {
        "points": ke.to_float_points(pts, display_keys),
        "faces": faces,
        "given_segments": _dedup_segments(given_segments),
        "dots": dots,
        "right_angles": right_angles,
        "default_camera": default_camera,
    }


def _coord_step_html(coord_desc: str, pts: dict, keys: list[str]) -> str:
    chunk_size = 4
    rows = []
    for i in range(0, len(keys), chunk_size):
        chunk = keys[i : i + chunk_size]
        rows.append(
            "$$"
            + ", \\quad ".join(rf"{_pt_tex(k)}{gk.tex_vec(pts[k])}" for k in chunk)
            + "$$"
        )
    return f"<p>{coord_desc}</p><p>各关键顶点的空间直角坐标为：</p>" + "".join(rows)


# ===================== 5 类题型通用装配器 =====================

def _build_line_plane(
    *,
    solid_id: str,
    template_id: str,
    seed_params: dict,
    problem_latex: str,
    coord_desc: str,
    pts: dict,
    key_vertices: list[str],
    display_keys: list[str],
    faces: list[list[str]],
    given_segments: list[list[str]],
    dots: list[str],
    right_angles: list[dict],
    default_camera: dict[str, float],
    constructions: list[dict],
    line_pts: tuple[str, str],
    plane_pts: tuple[str, str, str],
) -> dict | None:
    l1, l2 = line_pts
    v = sp.Matrix([sp.simplify(c) for c in (pts[l2] - pts[l1])])
    if v.norm() == 0:
        return None
    n_s, normal_html = _plane_normal_derivation(pts, plane_pts, r"\vec{n}")
    if n_s.norm() == 0:
        return None

    sin_val = gk.line_plane_angle_sin(v, n_s)
    if not (sin_val.is_real and sin_val > 0 and sin_val < 1):
        return None
    if not gk.is_clean(sin_val):
        return None

    ans_tex = gk.tex(sin_val)
    ans_plain = ke.plain_expr(sin_val)
    dot_abs = sp.simplify(sp.Abs(v.dot(n_s)))
    norm_v = sp.simplify(v.norm())
    norm_n = sp.simplify(n_s.norm())
    plane_name = _plane_tex(plane_pts)
    vec_l = _vec_tex(l1, l2)

    steps = [
        {
            "title": "建立空间直角坐标系",
            "content_md": _coord_step_html(coord_desc, pts, key_vertices),
        },
        {
            "title": "求构造点与直线方向向量",
            "content_md": (
                _build_constructions_step(pts, constructions)
                + rf"<p>由此可得直线 ${_pt_tex(l1)}{_pt_tex(l2)}$ 的方向向量为：</p>"
                + rf"$${vec_l} = {_pt_tex(l2)} - {_pt_tex(l1)} = {gk.tex_vec(v)}$$"
            ),
        },
        {
            "title": f"求平面 ${plane_name}$ 的法向量",
            "content_md": normal_html,
        },
        {
            "title": "代入线面角公式求解",
            "content_md": (
                rf"<p>设直线 ${_pt_tex(l1)}{_pt_tex(l2)}$ 与平面 ${plane_name}$ 所成角为 $\theta$，由线面角公式：</p>"
                rf"$$\sin\theta = \frac{{|{vec_l} \cdot \vec{{n}}|}}{{|{vec_l}|\,|\vec{{n}}|}}$$"
                rf"<p>计算得 $|{vec_l} \cdot \vec{{n}}| = {gk.tex(dot_abs)}$，$|{vec_l}| = {gk.tex(norm_v)}$，$|\vec{{n}}| = {gk.tex(norm_n)}$。</p>"
                rf"<p>代入化简得：</p>"
                rf"$$\sin\theta = \frac{{{gk.tex(dot_abs)}}}{{{gk.tex(norm_v)} \times {gk.tex(norm_n)}}} = {ans_tex}$$"
                rf"<p>故所求线面角的正弦值为 ${ans_tex}$。</p>"
            ),
        },
    ]

    return {
        "solid": solid_id,
        "solid_label": SOLID_LABELS[solid_id],
        "qtype": "line_plane_angle",
        "qtype_label": QTYPE_LABELS["line_plane_angle"],
        "template_id": template_id,
        "params": seed_params,
        "problem_latex": problem_latex,
        "problem_plain": ke.strip_latex_to_plain(problem_latex),
        "answer_label": "所求线面角的正弦值",
        "answer_latex": ans_tex,
        "answer_plain": ans_plain,
        "steps": steps,
        "figure": _make_figure(pts, display_keys, faces, given_segments, dots, right_angles, default_camera),
    }


def _build_dihedral(
    *,
    solid_id: str,
    template_id: str,
    seed_params: dict,
    problem_latex: str,
    coord_desc: str,
    pts: dict,
    key_vertices: list[str],
    display_keys: list[str],
    faces: list[list[str]],
    given_segments: list[list[str]],
    dots: list[str],
    right_angles: list[dict],
    default_camera: dict[str, float],
    constructions: list[dict],
    plane1_pts: tuple[str, str, str],
    plane2_pts: tuple[str, str, str],
    hinge_check: tuple[str, str, str, str] | None = None,
) -> dict | None:
    n1, n1_html = _plane_normal_derivation(pts, plane1_pts, r"\vec{n}_1")
    n2, n2_html = _plane_normal_derivation(pts, plane2_pts, r"\vec{n}_2")
    if n1.norm() == 0 or n2.norm() == 0:
        return None

    cos_val = sp.simplify(sp.Abs(gk.dihedral_cos_from_normals(n1, n2)))
    if not (cos_val.is_real and cos_val > 0 and cos_val < 1):
        return None
    if not gk.is_clean(cos_val):
        return None

    if hinge_check is not None:
        ea, eb, q1, q2 = hinge_check
        cos_dih = sp.simplify(sp.Abs(gk.dihedral_cos(pts[ea], pts[eb], pts[q1], pts[q2])))
        if sp.simplify(cos_dih - cos_val) != 0:
            return None

    ans_tex = gk.tex(cos_val)
    ans_plain = ke.plain_expr(cos_val)
    dot_abs = sp.simplify(sp.Abs(n1.dot(n2)))
    norm_n1 = sp.simplify(n1.norm())
    norm_n2 = sp.simplify(n2.norm())
    p1_name = _plane_tex(plane1_pts)
    p2_name = _plane_tex(plane2_pts)

    steps = [
        {
            "title": "建立空间直角坐标系",
            "content_md": _coord_step_html(coord_desc, pts, key_vertices),
        },
        {
            "title": f"求构造点与平面 ${p1_name}$ 的法向量",
            "content_md": _build_constructions_step(pts, constructions) + n1_html,
        },
        {
            "title": f"求平面 ${p2_name}$ 的法向量",
            "content_md": n2_html,
        },
        {
            "title": "求两平面夹角的余弦值",
            "content_md": (
                rf"<p>设平面 ${p1_name}$ 与平面 ${p2_name}$ 的夹角为 $\theta$（$\theta \in (0, \frac{{\pi}}{{2}}]$），则：</p>"
                rf"$$\cos\theta = \frac{{|\vec{{n}}_1 \cdot \vec{{n}}_2|}}{{|\vec{{n}}_1|\,|\vec{{n}}_2|}}$$"
                rf"<p>计算得 $|\vec{{n}}_1 \cdot \vec{{n}}_2| = {gk.tex(dot_abs)}$，$|\vec{{n}}_1| = {gk.tex(norm_n1)}$，$|\vec{{n}}_2| = {gk.tex(norm_n2)}$。</p>"
                rf"<p>代入化简得：</p>"
                rf"$$\cos\theta = \frac{{{gk.tex(dot_abs)}}}{{{gk.tex(norm_n1)} \times {gk.tex(norm_n2)}}} = {ans_tex}$$"
                rf"<p>故两平面夹角的余弦值为 ${ans_tex}$。</p>"
            ),
        },
    ]

    return {
        "solid": solid_id,
        "solid_label": SOLID_LABELS[solid_id],
        "qtype": "dihedral",
        "qtype_label": QTYPE_LABELS["dihedral"],
        "template_id": template_id,
        "params": seed_params,
        "problem_latex": problem_latex,
        "problem_plain": ke.strip_latex_to_plain(problem_latex),
        "answer_label": "两平面夹角的余弦值",
        "answer_latex": ans_tex,
        "answer_plain": ans_plain,
        "steps": steps,
        "figure": _make_figure(pts, display_keys, faces, given_segments, dots, right_angles, default_camera),
    }


def _build_line_line(
    *,
    solid_id: str,
    template_id: str,
    seed_params: dict,
    problem_latex: str,
    coord_desc: str,
    pts: dict,
    key_vertices: list[str],
    display_keys: list[str],
    faces: list[list[str]],
    given_segments: list[list[str]],
    dots: list[str],
    right_angles: list[dict],
    default_camera: dict[str, float],
    constructions: list[dict],
    line1: tuple[str, str],
    line2: tuple[str, str],
) -> dict | None:
    a1, b1 = line1
    a2, b2 = line2
    d1 = sp.Matrix([sp.simplify(c) for c in (pts[b1] - pts[a1])])
    d2 = sp.Matrix([sp.simplify(c) for c in (pts[b2] - pts[a2])])
    if d1.norm() == 0 or d2.norm() == 0:
        return None
    # 确保两条直线确为异面直线（混合积非零）
    skew_det = sp.simplify((pts[a2] - pts[a1]).dot(d1.cross(d2)))
    if skew_det == 0:
        return None

    cos_val = gk.line_line_angle_cos(d1, d2)
    if not (cos_val.is_real and cos_val > 0 and cos_val < 1):
        return None
    if not gk.is_clean(cos_val):
        return None

    ans_tex = gk.tex(cos_val)
    ans_plain = ke.plain_expr(cos_val)
    dot_abs = sp.simplify(sp.Abs(d1.dot(d2)))
    norm_d1 = sp.simplify(d1.norm())
    norm_d2 = sp.simplify(d2.norm())
    v1_tex, v2_tex = _vec_tex(a1, b1), _vec_tex(a2, b2)

    steps = [
        {
            "title": "建立空间直角坐标系",
            "content_md": _coord_step_html(coord_desc, pts, key_vertices),
        },
        {
            "title": "求构造点与两条直线的方向向量",
            "content_md": (
                _build_constructions_step(pts, constructions)
                + rf"<p>两条异面直线的方向向量分别为：</p>"
                + rf"$${v1_tex} = {gk.tex_vec(d1)}, \quad {v2_tex} = {gk.tex_vec(d2)}$$"
            ),
        },
        {
            "title": "计算方向向量的数量积与模长",
            "content_md": (
                rf"$$|{v1_tex} \cdot {v2_tex}| = {gk.tex(dot_abs)}$$"
                rf"$$|{v1_tex}| = {gk.tex(norm_d1)}, \quad |{v2_tex}| = {gk.tex(norm_d2)}$$"
            ),
        },
        {
            "title": "代入异面直线夹角公式求解",
            "content_md": (
                rf"<p>设异面直线 ${_pt_tex(a1)}{_pt_tex(b1)}$ 与 ${_pt_tex(a2)}{_pt_tex(b2)}$ 所成角为 $\theta$，则：</p>"
                rf"$$\cos\theta = \frac{{|{v1_tex} \cdot {v2_tex}|}}{{|{v1_tex}|\,|{v2_tex}|}} = "
                rf"\frac{{{gk.tex(dot_abs)}}}{{{gk.tex(norm_d1)} \times {gk.tex(norm_d2)}}} = {ans_tex}$$"
                rf"<p>故所求异面直线夹角的余弦值为 ${ans_tex}$。</p>"
            ),
        },
    ]

    return {
        "solid": solid_id,
        "solid_label": SOLID_LABELS[solid_id],
        "qtype": "line_line_angle",
        "qtype_label": QTYPE_LABELS["line_line_angle"],
        "template_id": template_id,
        "params": seed_params,
        "problem_latex": problem_latex,
        "problem_plain": ke.strip_latex_to_plain(problem_latex),
        "answer_label": "异面直线夹角的余弦值",
        "answer_latex": ans_tex,
        "answer_plain": ans_plain,
        "steps": steps,
        "figure": _make_figure(pts, display_keys, faces, given_segments, dots, right_angles, default_camera),
    }


def _build_point_plane_distance(
    *,
    solid_id: str,
    template_id: str,
    seed_params: dict,
    problem_latex: str,
    coord_desc: str,
    pts: dict,
    key_vertices: list[str],
    display_keys: list[str],
    faces: list[list[str]],
    given_segments: list[list[str]],
    dots: list[str],
    right_angles: list[dict],
    default_camera: dict[str, float],
    constructions: list[dict],
    target_pt: str,
    plane_pts: tuple[str, str, str],
) -> dict | None:
    p0 = plane_pts[0]
    n_s, n_html = _plane_normal_derivation(pts, plane_pts, r"\vec{n}")
    if n_s.norm() == 0:
        return None
    dist = gk.point_plane_distance(pts[target_pt], pts[p0], n_s)
    if not (dist.is_real and dist > 0):
        return None
    if not gk.is_clean(dist):
        return None

    ans_tex = gk.tex(dist)
    ans_plain = ke.plain_expr(dist)
    vec_p0p = sp.Matrix([sp.simplify(c) for c in (pts[target_pt] - pts[p0])])
    dot_abs = sp.simplify(sp.Abs(vec_p0p.dot(n_s)))
    norm_n = sp.simplify(n_s.norm())
    plane_name = _plane_tex(plane_pts)
    vp_tex = _vec_tex(p0, target_pt)

    steps = [
        {
            "title": "建立空间直角坐标系",
            "content_md": _coord_step_html(coord_desc, pts, key_vertices),
        },
        {
            "title": "求构造点与点面连接向量",
            "content_md": (
                _build_constructions_step(pts, constructions)
                + rf"<p>取平面 ${plane_name}$ 上一点 ${_pt_tex(p0)}$，连接点 ${_pt_tex(target_pt)}$ 得向量：</p>"
                + rf"$${vp_tex} = {_pt_tex(target_pt)} - {_pt_tex(p0)} = {gk.tex_vec(vec_p0p)}$$"
            ),
        },
        {
            "title": f"求平面 ${plane_name}$ 的法向量",
            "content_md": n_html,
        },
        {
            "title": "代入点到平面距离公式求解",
            "content_md": (
                rf"<p>设点 ${_pt_tex(target_pt)}$ 到平面 ${plane_name}$ 的距离为 $d$，由空间向量距离公式：</p>"
                rf"$$d = \frac{{|{vp_tex} \cdot \vec{{n}}|}}{{|\vec{{n}}|}}$$"
                rf"<p>计算得 $|{vp_tex} \cdot \vec{{n}}| = {gk.tex(dot_abs)}$，$|\vec{{n}}| = {gk.tex(norm_n)}$。</p>"
                rf"<p>代入化简得：</p>"
                rf"$$d = \frac{{{gk.tex(dot_abs)}}}{{{gk.tex(norm_n)}}} = {ans_tex}$$"
                rf"<p>故点 ${_pt_tex(target_pt)}$ 到平面 ${plane_name}$ 的距离为 ${ans_tex}$。</p>"
            ),
        },
    ]

    return {
        "solid": solid_id,
        "solid_label": SOLID_LABELS[solid_id],
        "qtype": "point_plane_distance",
        "qtype_label": QTYPE_LABELS["point_plane_distance"],
        "template_id": template_id,
        "params": seed_params,
        "problem_latex": problem_latex,
        "problem_plain": ke.strip_latex_to_plain(problem_latex),
        "answer_label": f"点 {ke.plain_pt_name(target_pt)} 到平面 {ke.plain_pt_name(plane_pts[0])}{ke.plain_pt_name(plane_pts[1])}{ke.plain_pt_name(plane_pts[2])} 的距离",
        "answer_latex": ans_tex,
        "answer_plain": ans_plain,
        "steps": steps,
        "figure": _make_figure(pts, display_keys, faces, given_segments, dots, right_angles, default_camera),
    }


def _build_tetra_volume(
    *,
    solid_id: str,
    template_id: str,
    seed_params: dict,
    problem_latex: str,
    coord_desc: str,
    pts: dict,
    key_vertices: list[str],
    display_keys: list[str],
    faces: list[list[str]],
    given_segments: list[list[str]],
    dots: list[str],
    right_angles: list[dict],
    default_camera: dict[str, float],
    constructions: list[dict],
    apex: str,
    base_pts: tuple[str, str, str],
) -> dict | None:
    b0, b1, b2 = base_pts
    vol = gk.volume_tetra(pts[apex], pts[b0], pts[b1], pts[b2])
    if not (vol.is_real and vol > 0):
        return None
    if not gk.is_clean(vol):
        return None

    u = sp.Matrix([sp.simplify(c) for c in (pts[b1] - pts[b0])])
    w = sp.Matrix([sp.simplify(c) for c in (pts[b2] - pts[b0])])
    ap_vec = sp.Matrix([sp.simplify(c) for c in (pts[apex] - pts[b0])])
    cross_uw = sp.Matrix([sp.simplify(c) for c in u.cross(w)])
    base_area = sp.simplify(cross_uw.norm() / 2)
    n_s = gk.simplify_vec(cross_uw)
    height = gk.point_plane_distance(pts[apex], pts[b0], n_s)

    # 双重交叉验证：1/3 * 底面积 * 高 == 四面体混合积公式
    if sp.simplify(sp.Rational(1, 3) * base_area * height - vol) != 0:
        return None

    ans_tex = gk.tex(vol)
    ans_plain = ke.plain_expr(vol)
    base_name = _plane_tex(base_pts)
    apex_t = _pt_tex(apex)

    if gk.is_clean(base_area) and gk.is_clean(height):
        step3_md = (
            rf"<p>先求底面 $\triangle {base_name}$ 的法向量与面积：</p>"
            rf"$${_vec_tex(b0, b1)} \times {_vec_tex(b0, b2)} = {gk.tex_vec(cross_uw)}$$"
            rf"$$S_{{\triangle {base_name}}} = \frac{{1}}{{2}}|{_vec_tex(b0, b1)} \times {_vec_tex(b0, b2)}| = {gk.tex(base_area)}$$"
            rf"<p>取平面 ${base_name}$ 的法向量 $\vec{{n}} = {gk.tex_vec(n_s)}$，点 ${apex_t}$ 到底面 ${base_name}$ 的高为：</p>"
            rf"$$h = \frac{{|{_vec_tex(b0, apex)} \cdot \vec{{n}}|}}{{|\vec{{n}}|}} = {gk.tex(height)}$$"
        )
        step4_md = (
            rf"<p>代入三棱锥体积公式 $V = \frac{{1}}{{3}} S_{{\triangle {base_name}}} \cdot h$ 得：</p>"
            rf"$$V = \frac{{1}}{{3}} \times {gk.tex(base_area)} \times {gk.tex(height)} = {ans_tex}$$"
            rf"<p>故所求三棱锥 ${apex_t}-{base_name}$ 的体积为 ${ans_tex}$。</p>"
        )
    else:
        mixed = sp.simplify(sp.Abs(cross_uw.dot(ap_vec)))
        step3_md = (
            rf"<p>在底面 $\triangle {base_name}$ 内计算向量叉积：</p>"
            rf"$${_vec_tex(b0, b1)} \times {_vec_tex(b0, b2)} = {gk.tex_vec(cross_uw)}$$"
            rf"<p>并写出向量 ${_vec_tex(b0, apex)} = {gk.tex_vec(ap_vec)}$。</p>"
        )
        step4_md = (
            rf"<p>利用空间向量混合积求三棱锥体积：$V = \frac{{1}}{{6}}|({_vec_tex(b0, b1)} \times {_vec_tex(b0, b2)}) \cdot {_vec_tex(b0, apex)}|$</p>"
            rf"$$V = \frac{{1}}{{6}} \times {gk.tex(mixed)} = {ans_tex}$$"
            rf"<p>故所求三棱锥 ${apex_t}-{base_name}$ 的体积为 ${ans_tex}$。</p>"
        )

    steps = [
        {
            "title": "建立空间直角坐标系",
            "content_md": _coord_step_html(coord_desc, pts, key_vertices),
        },
        {
            "title": "求构造点与底面边向量",
            "content_md": (
                _build_constructions_step(pts, constructions)
                + rf"<p>底面 $\triangle {base_name}$ 的两条边向量为：</p>"
                + rf"$${_vec_tex(b0, b1)} = {gk.tex_vec(u)}, \quad {_vec_tex(b0, b2)} = {gk.tex_vec(w)}$$"
            ),
        },
        {
            "title": "求底面特征与高",
            "content_md": step3_md,
        },
        {
            "title": "代入三棱锥体积公式求解",
            "content_md": step4_md,
        },
    ]

    return {
        "solid": solid_id,
        "solid_label": SOLID_LABELS[solid_id],
        "qtype": "volume",
        "qtype_label": QTYPE_LABELS["volume"],
        "template_id": template_id,
        "params": seed_params,
        "problem_latex": problem_latex,
        "problem_plain": ke.strip_latex_to_plain(problem_latex),
        "answer_label": f"三棱锥 {ke.plain_pt_name(apex)}-{''.join(ke.plain_pt_name(x) for x in base_pts)} 的体积",
        "answer_latex": ans_tex,
        "answer_plain": ans_plain,
        "steps": steps,
        "figure": _make_figure(pts, display_keys, faces, given_segments, dots, right_angles, default_camera),
    }


# ===================== 1. 正方体 (cube) =====================

_CUBE_VERTS = ["A", "B", "C", "D", "A1", "B1", "C1", "D1"]
_CUBE_COORD_DESC = "以顶点 $A$ 为原点，$AB$、$AD$、$AA_1$ 所在直线分别为 $x$ 轴、$y$ 轴、$z$ 轴建立空间直角坐标系。"
_CUBE_CAM = {"az": 122, "el": 23}


def tmpl_cube_lpa(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = gk.cube(a)
    variant = rng.choice(["A1BD", "BB1D1D"])
    if variant == "A1BD":
        c1, desc = _pick_construction(rng, pts, "E", "D", "D1")
        prob = f"在正方体 $ABCD-A_1B_1C_1D_1$ 中，棱长为 ${a}$，{desc}，求直线 $BE$ 与平面 $A_1BD$ 所成角的正弦值。"
        return _build_line_plane(
            solid_id="cube", template_id="cube_lpa_a1bd",
            seed_params={"a": a, "ratio": c1["ratio"]},
            problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
            key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
            faces=ke.faces_cuboid(),
            given_segments=[["B", "E"], ["A1", "B"], ["A1", "D"], ["B", "D"]],
            dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
            constructions=[c1], line_pts=("B", "E"), plane_pts=("A1", "B", "D"),
        )
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正方体 $ABCD-A_1B_1C_1D_1$ 中，棱长为 ${a}$，{desc}，求直线 $A_1E$ 与平面 $BB_1D_1D$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="cube", template_id="cube_lpa_bb1d1d",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A1", "E"], ["B1", "D1"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], line_pts=("A1", "E"), plane_pts=("B", "B1", "D"),
    )


def tmpl_cube_dihedral(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = gk.cube(a)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正方体 $ABCD-A_1B_1C_1D_1$ 中，棱长为 ${a}$，{desc}，求平面 $EBD$ 与平面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="cube", template_id="cube_dih_ebd",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "D"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_cube_ll(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = gk.cube(a)
    c1, desc1 = _pick_construction(rng, pts, "E", "B", "B1")
    c2, desc2 = _pick_construction(rng, pts, "F", "C1", "D1", allow_trisect=False)
    prob = f"在正方体 $ABCD-A_1B_1C_1D_1$ 中，棱长为 ${a}$，{desc1}，{desc2}，求异面直线 $AE$ 与 $BF$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="cube", template_id="cube_ll_ae_bf",
        seed_params={"a": a, "r1": c1["ratio"], "r2": c2["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E", "F"],
        faces=ke.faces_cuboid(),
        given_segments=[["A", "E"], ["B", "F"]],
        dots=["E", "F"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1, c2], line1=("A", "E"), line2=("B", "F"),
    )


def tmpl_cube_dist(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = gk.cube(a)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正方体 $ABCD-A_1B_1C_1D_1$ 中，棱长为 ${a}$，{desc}，求点 $E$ 到平面 $A_1BD$ 的距离。"
    return _build_point_plane_distance(
        solid_id="cube", template_id="cube_dist_e_a1bd",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A1", "B"], ["A1", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], target_pt="E", plane_pts=("A1", "B", "D"),
    )


def tmpl_cube_vol(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = gk.cube(a)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正方体 $ABCD-A_1B_1C_1D_1$ 中，棱长为 ${a}$，{desc}，求三棱锥 $E-A_1BD$ 的体积。"
    return _build_tetra_volume(
        solid_id="cube", template_id="cube_vol_e_a1bd",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A1", "B"], ["A1", "D"], ["B", "D"], ["E", "A1"], ["E", "B"], ["E", "D"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], apex="E", base_pts=("A1", "B", "D"),
    )


# ===================== 2. 长方体 (cuboid) =====================

def _sample_cuboid_dims(rng: random.Random) -> tuple[int, int, int]:
    while True:
        lx, ly, lz = (rng.choice([1, 2, 3, 4, 6]) for _ in range(3))
        if not (lx == ly == lz):
            return lx, ly, lz


def tmpl_cuboid_lpa(rng: random.Random) -> dict | None:
    lx, ly, lz = _sample_cuboid_dims(rng)
    pts = gk.cuboid(lx, ly, lz)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在长方体 $ABCD-A_1B_1C_1D_1$ 中，$AB = {lx}$，$AD = {ly}$，$AA_1 = {lz}$，{desc}，求直线 $AE$ 与平面 $A_1BD$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="cuboid", template_id="cuboid_lpa_ae_a1bd",
        seed_params={"lx": lx, "ly": ly, "lz": lz, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A", "E"], ["A1", "B"], ["A1", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("A1", "B", "D"),
    )


def tmpl_cuboid_dihedral(rng: random.Random) -> dict | None:
    lx, ly, lz = _sample_cuboid_dims(rng)
    pts = gk.cuboid(lx, ly, lz)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在长方体 $ABCD-A_1B_1C_1D_1$ 中，$AB = {lx}$，$AD = {ly}$，$AA_1 = {lz}$，{desc}，求平面 $EBD$ 与平面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="cuboid", template_id="cuboid_dih_ebd",
        seed_params={"lx": lx, "ly": ly, "lz": lz, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "D"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_cuboid_ll(rng: random.Random) -> dict | None:
    lx, ly, lz = _sample_cuboid_dims(rng)
    pts = gk.cuboid(lx, ly, lz)
    variant = rng.choice(["a1b_b1c", "ae_b1d1"])
    if variant == "a1b_b1c":
        prob = f"在长方体 $ABCD-A_1B_1C_1D_1$ 中，$AB = {lx}$，$AD = {ly}$，$AA_1 = {lz}$，求异面直线 $A_1B$ 与 $B_1C$ 所成角的余弦值。"
        return _build_line_line(
            solid_id="cuboid", template_id="cuboid_ll_a1b_b1c",
            seed_params={"lx": lx, "ly": ly, "lz": lz},
            problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
            key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS,
            faces=ke.faces_cuboid(),
            given_segments=[["A1", "B"], ["B1", "C"]],
            dots=[], right_angles=[], default_camera=_CUBE_CAM,
            constructions=[], line1=("A1", "B"), line2=("B1", "C"),
        )
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在长方体 $ABCD-A_1B_1C_1D_1$ 中，$AB = {lx}$，$AD = {ly}$，$AA_1 = {lz}$，{desc}，求异面直线 $AE$ 与 $B_1D_1$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="cuboid", template_id="cuboid_ll_ae_b1d1",
        seed_params={"lx": lx, "ly": ly, "lz": lz, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A", "E"], ["B1", "D1"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], line1=("A", "E"), line2=("B1", "D1"),
    )


def tmpl_cuboid_dist(rng: random.Random) -> dict | None:
    lx, ly, lz = _sample_cuboid_dims(rng)
    pts = gk.cuboid(lx, ly, lz)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在长方体 $ABCD-A_1B_1C_1D_1$ 中，$AB = {lx}$，$AD = {ly}$，$AA_1 = {lz}$，{desc}，求点 $A$ 到平面 $EBD$ 的距离。"
    return _build_point_plane_distance(
        solid_id="cuboid", template_id="cuboid_dist_a_ebd",
        seed_params={"lx": lx, "ly": ly, "lz": lz, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], target_pt="A", plane_pts=("E", "B", "D"),
    )


def tmpl_cuboid_vol(rng: random.Random) -> dict | None:
    lx, ly, lz = _sample_cuboid_dims(rng)
    pts = gk.cuboid(lx, ly, lz)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在长方体 $ABCD-A_1B_1C_1D_1$ 中，$AB = {lx}$，$AD = {ly}$，$AA_1 = {lz}$，{desc}，求三棱锥 $A_1-BDE$ 的体积。"
    return _build_tetra_volume(
        solid_id="cuboid", template_id="cuboid_vol_a1_bde",
        seed_params={"lx": lx, "ly": ly, "lz": lz, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_CUBE_COORD_DESC, pts=pts,
        key_vertices=_CUBE_VERTS, display_keys=_CUBE_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A1", "B"], ["A1", "D"], ["A1", "E"], ["B", "D"], ["B", "E"], ["D", "E"]],
        dots=["E"], right_angles=[], default_camera=_CUBE_CAM,
        constructions=[c1], apex="A1", base_pts=("B", "D", "E"),
    )


# ===================== 3. 正四棱锥 (regular_quad_pyramid) =====================

_RQP_VERTS = ["P", "A", "B", "C", "D"]
_RQP_COORD_DESC = "取底面正方形 $ABCD$ 的中心 $O$ 为原点，对角线 $AC$、$BD$ 分别为 $x$ 轴、$y$ 轴，$OP$ 为 $z$ 轴建立空间直角坐标系。"
_RQP_CAM = {"az": 248, "el": 22}


def tmpl_rqp_lpa(rng: random.Random) -> dict | None:
    a = rng.choice([2, 4, 6])
    h = rng.choice([1, 2, 3, 4])
    pts = gk.regular_quad_pyramid(a, h)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四棱锥 $P-ABCD$ 中，底面边长为 ${a}$，高为 ${h}$，{desc}，求直线 $BE$ 与平面 $PAC$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="regular_quad_pyramid", template_id="rqp_lpa_be_pac",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQP_COORD_DESC, pts=pts,
        key_vertices=_RQP_VERTS, display_keys=_RQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["B", "E"], ["A", "C"]],
        dots=["E"], right_angles=[], default_camera=_RQP_CAM,
        constructions=[c1], line_pts=("B", "E"), plane_pts=("P", "A", "C"),
    )


def tmpl_rqp_dihedral(rng: random.Random) -> dict | None:
    a = rng.choice([2, 4, 6])
    h = rng.choice([1, 2, 3, 4])
    pts = gk.regular_quad_pyramid(a, h)
    variant = rng.choice(["PAB_PBC", "EBD_ABCD"])
    if variant == "PAB_PBC":
        prob = f"在正四棱锥 $P-ABCD$ 中，底面边长为 ${a}$，高为 ${h}$，求侧面 $PAB$ 与侧面 $PBC$ 夹角的余弦值。"
        return _build_dihedral(
            solid_id="regular_quad_pyramid", template_id="rqp_dih_pab_pbc",
            seed_params={"a": a, "h": h},
            problem_latex=prob, coord_desc=_RQP_COORD_DESC, pts=pts,
            key_vertices=_RQP_VERTS, display_keys=_RQP_VERTS,
            faces=ke.faces_quad_pyramid(),
            given_segments=[], dots=[], right_angles=[], default_camera=_RQP_CAM,
            constructions=[], plane1_pts=("P", "A", "B"), plane2_pts=("P", "B", "C"),
            hinge_check=("P", "B", "A", "C"),
        )
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四棱锥 $P-ABCD$ 中，底面边长为 ${a}$，高为 ${h}$，{desc}，求平面 $EBD$ 与底面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="regular_quad_pyramid", template_id="rqp_dih_ebd_abcd",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQP_COORD_DESC, pts=pts,
        key_vertices=_RQP_VERTS, display_keys=_RQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_RQP_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "C"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_rqp_ll(rng: random.Random) -> dict | None:
    a = rng.choice([2, 4, 6])
    h = rng.choice([1, 2, 3, 4])
    pts = gk.regular_quad_pyramid(a, h)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四棱锥 $P-ABCD$ 中，底面边长为 ${a}$，高为 ${h}$，{desc}，求异面直线 $BE$ 与 $PA$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="regular_quad_pyramid", template_id="rqp_ll_be_pa",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQP_COORD_DESC, pts=pts,
        key_vertices=_RQP_VERTS, display_keys=_RQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["B", "E"]],
        dots=["E"], right_angles=[], default_camera=_RQP_CAM,
        constructions=[c1], line1=("B", "E"), line2=("P", "A"),
    )


def tmpl_rqp_dist(rng: random.Random) -> dict | None:
    a = rng.choice([2, 4, 6])
    h = rng.choice([1, 2, 3, 4])
    pts = gk.regular_quad_pyramid(a, h)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四棱锥 $P-ABCD$ 中，底面边长为 ${a}$，高为 ${h}$，{desc}，求点 $E$ 到平面 $PAD$ 的距离。"
    return _build_point_plane_distance(
        solid_id="regular_quad_pyramid", template_id="rqp_dist_e_pad",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQP_COORD_DESC, pts=pts,
        key_vertices=_RQP_VERTS, display_keys=_RQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[],
        dots=["E"], right_angles=[], default_camera=_RQP_CAM,
        constructions=[c1], target_pt="E", plane_pts=("P", "A", "D"),
    )


def tmpl_rqp_vol(rng: random.Random) -> dict | None:
    a = rng.choice([2, 4, 6])
    h = rng.choice([2, 3, 4, 6])
    pts = gk.regular_quad_pyramid(a, h)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四棱锥 $P-ABCD$ 中，底面边长为 ${a}$，高为 ${h}$，{desc}，求三棱锥 $E-ABD$ 的体积。"
    return _build_tetra_volume(
        solid_id="regular_quad_pyramid", template_id="rqp_vol_e_abd",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQP_COORD_DESC, pts=pts,
        key_vertices=_RQP_VERTS, display_keys=_RQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["B", "D"], ["E", "A"], ["E", "B"], ["E", "D"]],
        dots=["E"], right_angles=[], default_camera=_RQP_CAM,
        constructions=[c1], apex="E", base_pts=("A", "B", "D"),
    )


# ===================== 4. 正四面体 (regular_tetrahedron) =====================

_RTET_VERTS = ["P", "A", "B", "C"]
_RTET_COORD_DESC = "取 $BC$ 的中点 $O$ 为原点，$OA$、$OC$ 分别为 $x$ 轴、$y$ 轴，过 $O$ 竖直向上为 $z$ 轴建立空间直角坐标系。"
_RTET_CAM = {"az": 236, "el": 22}


def tmpl_rtet_lpa(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = ke.regular_tetrahedron_flat(a)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四面体 $P-ABC$ 中，棱长为 ${a}$，{desc}，求直线 $AE$ 与底面 $ABC$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="regular_tetrahedron", template_id="rtet_lpa_ae_abc",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTET_COORD_DESC, pts=pts,
        key_vertices=_RTET_VERTS, display_keys=_RTET_VERTS + ["E"],
        faces=ke.faces_tri_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=[], default_camera=_RTET_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("A", "B", "C"),
    )


def tmpl_rtet_dihedral(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = ke.regular_tetrahedron_flat(a)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四面体 $P-ABC$ 中，棱长为 ${a}$，{desc}，求平面 $EAB$ 与底面 $ABC$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="regular_tetrahedron", template_id="rtet_dih_eab_abc",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTET_COORD_DESC, pts=pts,
        key_vertices=_RTET_VERTS, display_keys=_RTET_VERTS + ["E"],
        faces=ke.faces_tri_pyramid(),
        given_segments=[["E", "A"], ["E", "B"]],
        dots=["E"], right_angles=[], default_camera=_RTET_CAM,
        constructions=[c1], plane1_pts=("E", "A", "B"), plane2_pts=("A", "B", "C"),
        hinge_check=("A", "B", "E", "C"),
    )


def tmpl_rtet_ll(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = ke.regular_tetrahedron_flat(a)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四面体 $P-ABC$ 中，棱长为 ${a}$，{desc}，求异面直线 $AE$ 与 $PB$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="regular_tetrahedron", template_id="rtet_ll_ae_pb",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTET_COORD_DESC, pts=pts,
        key_vertices=_RTET_VERTS, display_keys=_RTET_VERTS + ["E"],
        faces=ke.faces_tri_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=[], default_camera=_RTET_CAM,
        constructions=[c1], line1=("A", "E"), line2=("P", "B"),
    )


def tmpl_rtet_dist(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = ke.regular_tetrahedron_flat(a)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在正四面体 $P-ABC$ 中，棱长为 ${a}$，{desc}，求点 $E$ 到平面 $PAB$ 的距离。"
    return _build_point_plane_distance(
        solid_id="regular_tetrahedron", template_id="rtet_dist_e_pab",
        seed_params={"a": a, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTET_COORD_DESC, pts=pts,
        key_vertices=_RTET_VERTS, display_keys=_RTET_VERTS + ["E"],
        faces=ke.faces_tri_pyramid(),
        given_segments=[],
        dots=["E"], right_angles=[], default_camera=_RTET_CAM,
        constructions=[c1], target_pt="E", plane_pts=("P", "A", "B"),
    )


def tmpl_rtet_vol(rng: random.Random) -> dict | None:
    a = rng.choice([2, 3, 4, 6])
    pts = ke.regular_tetrahedron_flat(a)
    use_sub = rng.choice([True, False])
    if use_sub:
        c1, desc = _pick_construction(rng, pts, "E", "P", "C")
        prob = f"在正四面体 $P-ABC$ 中，棱长为 ${a}$，{desc}，求三棱锥 $E-ABC$ 的体积。"
        return _build_tetra_volume(
            solid_id="regular_tetrahedron", template_id="rtet_vol_e_abc",
            seed_params={"a": a, "ratio": c1["ratio"]},
            problem_latex=prob, coord_desc=_RTET_COORD_DESC, pts=pts,
            key_vertices=_RTET_VERTS, display_keys=_RTET_VERTS + ["E"],
            faces=ke.faces_tri_pyramid(),
            given_segments=[["E", "A"], ["E", "B"]],
            dots=["E"], right_angles=[], default_camera=_RTET_CAM,
            constructions=[c1], apex="E", base_pts=("A", "B", "C"),
        )
    prob = f"已知正四面体 $P-ABC$ 的棱长为 ${a}$，求正四面体 $P-ABC$ 的体积。"
    return _build_tetra_volume(
        solid_id="regular_tetrahedron", template_id="rtet_vol_p_abc",
        seed_params={"a": a},
        problem_latex=prob, coord_desc=_RTET_COORD_DESC, pts=pts,
        key_vertices=_RTET_VERTS, display_keys=_RTET_VERTS,
        faces=ke.faces_tri_pyramid(),
        given_segments=[],
        dots=[], right_angles=[], default_camera=_RTET_CAM,
        constructions=[], apex="P", base_pts=("A", "B", "C"),
    )


# ===================== 5. 直三棱柱 / 正三棱柱 (right_tri_prism) =====================

_RTP_VERTS = ["A", "B", "C", "A1", "B1", "C1"]
_RTP_RA_COORD_DESC = "以底面直角顶点 $C$ 为原点，$CA$、$CB$、$CC_1$ 分别为 $x$ 轴、$y$ 轴、$z$ 轴建立空间直角坐标系。"
_RTP_REG_COORD_DESC = "取 $BC$ 的中点 $O$ 为原点，$OA$、$OB$ 分别为 $x$ 轴、$y$ 轴，过 $O$ 竖直向上为 $z$ 轴建立空间直角坐标系。"
_RTP_CAM = {"az": 225, "el": 22}


def tmpl_rtp_lpa(rng: random.Random) -> dict | None:
    if rng.choice(["right_angle", "regular"]) == "right_angle":
        a, b, h = rng.choice([2, 3, 4]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4])
        pts = ke.right_tri_prism_right_angle(a, b, h)
        c1, desc = _pick_construction(rng, pts, "D", "A", "B")
        prob = (
            f"在直三棱柱 $ABC-A_1B_1C_1$ 中，$\\angle ACB = 90^\\circ$，$AC = {a}$，$BC = {b}$，$CC_1 = {h}$，"
            f"{desc}，求直线 $C_1D$ 与平面 $ABB_1A_1$ 所成角的正弦值。"
        )
        return _build_line_plane(
            solid_id="right_tri_prism", template_id="rtp_ra_lpa_c1d",
            seed_params={"a": a, "b": b, "h": h, "ratio": c1["ratio"]},
            problem_latex=prob, coord_desc=_RTP_RA_COORD_DESC, pts=pts,
            key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
            faces=ke.faces_tri_prism(),
            given_segments=[["C1", "D"]],
            dots=["D"], right_angles=[{"v": "C", "a": "A", "b": "B"}], default_camera=_RTP_CAM,
            constructions=[c1], line_pts=("C1", "D"), plane_pts=("A", "B", "A1"),
        )
    a, h = rng.choice([2, 4, 6]), rng.choice([2, 3, 4])
    pts = ke.regular_tri_prism(a, h)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正三棱柱 $ABC-A_1B_1C_1$ 中，底面边长为 ${a}$，侧棱长为 ${h}$，{desc}，求直线 $AE$ 与平面 $ABB_1A_1$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="right_tri_prism", template_id="rtp_reg_lpa_ae",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTP_REG_COORD_DESC, pts=pts,
        key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["E"],
        faces=ke.faces_tri_prism(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=[], default_camera=_RTP_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("A", "B", "A1"),
    )


def tmpl_rtp_dihedral(rng: random.Random) -> dict | None:
    if rng.choice(["right_angle", "regular"]) == "right_angle":
        a, b, h = rng.choice([2, 3, 4]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4])
        pts = ke.right_tri_prism_right_angle(a, b, h)
        c1, desc = _pick_construction(rng, pts, "D", "A", "A1")
        prob = (
            f"在直三棱柱 $ABC-A_1B_1C_1$ 中，$\\angle ACB = 90^\\circ$，$AC = {a}$，$BC = {b}$，$CC_1 = {h}$，"
            f"{desc}，求平面 $DBC$ 与底面 $ABC$ 夹角的余弦值。"
        )
        return _build_dihedral(
            solid_id="right_tri_prism", template_id="rtp_ra_dih_dbc",
            seed_params={"a": a, "b": b, "h": h, "ratio": c1["ratio"]},
            problem_latex=prob, coord_desc=_RTP_RA_COORD_DESC, pts=pts,
            key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
            faces=ke.faces_tri_prism(),
            given_segments=[["D", "B"], ["D", "C"]],
            dots=["D"], right_angles=[{"v": "C", "a": "A", "b": "B"}], default_camera=_RTP_CAM,
            constructions=[c1], plane1_pts=("D", "B", "C"), plane2_pts=("A", "B", "C"),
            hinge_check=("B", "C", "D", "A"),
        )
    a, h = rng.choice([2, 4, 6]), rng.choice([2, 3, 4])
    pts = ke.regular_tri_prism(a, h)
    c1, desc = _pick_construction(rng, pts, "D", "A", "A1")
    prob = f"在正三棱柱 $ABC-A_1B_1C_1$ 中，底面边长为 ${a}$，侧棱长为 ${h}$，{desc}，求平面 $DBC$ 与底面 $ABC$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="right_tri_prism", template_id="rtp_reg_dih_dbc",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTP_REG_COORD_DESC, pts=pts,
        key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
        faces=ke.faces_tri_prism(),
        given_segments=[["D", "B"], ["D", "C"]],
        dots=["D"], right_angles=[], default_camera=_RTP_CAM,
        constructions=[c1], plane1_pts=("D", "B", "C"), plane2_pts=("A", "B", "C"),
        hinge_check=("B", "C", "D", "A"),
    )


def tmpl_rtp_ll(rng: random.Random) -> dict | None:
    if rng.choice(["right_angle", "regular"]) == "right_angle":
        a, b, h = rng.choice([2, 3, 4]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4])
        pts = ke.right_tri_prism_right_angle(a, b, h)
        c1, desc = _pick_construction(rng, pts, "D", "A", "B")
        prob = (
            f"在直三棱柱 $ABC-A_1B_1C_1$ 中，$\\angle ACB = 90^\\circ$，$AC = {a}$，$BC = {b}$，$CC_1 = {h}$，"
            f"{desc}，求异面直线 $C_1D$ 与 $A_1B$ 所成角的余弦值。"
        )
        return _build_line_line(
            solid_id="right_tri_prism", template_id="rtp_ra_ll_c1d_a1b",
            seed_params={"a": a, "b": b, "h": h, "ratio": c1["ratio"]},
            problem_latex=prob, coord_desc=_RTP_RA_COORD_DESC, pts=pts,
            key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
            faces=ke.faces_tri_prism(),
            given_segments=[["C1", "D"], ["A1", "B"]],
            dots=["D"], right_angles=[{"v": "C", "a": "A", "b": "B"}], default_camera=_RTP_CAM,
            constructions=[c1], line1=("C1", "D"), line2=("A1", "B"),
        )
    a, h = rng.choice([2, 4, 6]), rng.choice([2, 3, 4])
    pts = ke.regular_tri_prism(a, h)
    c1, desc = _pick_construction(rng, pts, "D", "B", "C", allow_trisect=False)
    prob = f"在正三棱柱 $ABC-A_1B_1C_1$ 中，底面边长为 ${a}$，侧棱长为 ${h}$，{desc}，求异面直线 $AD$ 与 $BC_1$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="right_tri_prism", template_id="rtp_reg_ll_ad_bc1",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTP_REG_COORD_DESC, pts=pts,
        key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
        faces=ke.faces_tri_prism(),
        given_segments=[["A", "D"], ["B", "C1"]],
        dots=["D"], right_angles=[], default_camera=_RTP_CAM,
        constructions=[c1], line1=("A", "D"), line2=("B", "C1"),
    )


def tmpl_rtp_dist(rng: random.Random) -> dict | None:
    if rng.choice(["right_angle", "regular"]) == "right_angle":
        a, b, h = rng.choice([2, 3, 4]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4])
        pts = ke.right_tri_prism_right_angle(a, b, h)
        c1, desc = _pick_construction(rng, pts, "D", "A", "A1")
        prob = (
            f"在直三棱柱 $ABC-A_1B_1C_1$ 中，$\\angle ACB = 90^\\circ$，$AC = {a}$，$BC = {b}$，$CC_1 = {h}$，"
            f"{desc}，求点 $A$ 到平面 $DBC$ 的距离。"
        )
        return _build_point_plane_distance(
            solid_id="right_tri_prism", template_id="rtp_ra_dist_a_dbc",
            seed_params={"a": a, "b": b, "h": h, "ratio": c1["ratio"]},
            problem_latex=prob, coord_desc=_RTP_RA_COORD_DESC, pts=pts,
            key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
            faces=ke.faces_tri_prism(),
            given_segments=[["D", "B"], ["D", "C"]],
            dots=["D"], right_angles=[{"v": "C", "a": "A", "b": "B"}], default_camera=_RTP_CAM,
            constructions=[c1], target_pt="A", plane_pts=("D", "B", "C"),
        )
    a, h = rng.choice([2, 4, 6]), rng.choice([2, 3, 4])
    pts = ke.regular_tri_prism(a, h)
    c1, desc = _pick_construction(rng, pts, "D", "A", "A1")
    prob = f"在正三棱柱 $ABC-A_1B_1C_1$ 中，底面边长为 ${a}$，侧棱长为 ${h}$，{desc}，求点 $C_1$ 到平面 $DBC$ 的距离。"
    return _build_point_plane_distance(
        solid_id="right_tri_prism", template_id="rtp_reg_dist_c1_dbc",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTP_REG_COORD_DESC, pts=pts,
        key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
        faces=ke.faces_tri_prism(),
        given_segments=[["D", "B"], ["D", "C"]],
        dots=["D"], right_angles=[], default_camera=_RTP_CAM,
        constructions=[c1], target_pt="C1", plane_pts=("D", "B", "C"),
    )


def tmpl_rtp_vol(rng: random.Random) -> dict | None:
    if rng.choice(["right_angle", "regular"]) == "right_angle":
        a, b, h = rng.choice([2, 3, 4]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4])
        pts = ke.right_tri_prism_right_angle(a, b, h)
        c1, desc = _pick_construction(rng, pts, "D", "C", "C1")
        prob = (
            f"在直三棱柱 $ABC-A_1B_1C_1$ 中，$\\angle ACB = 90^\\circ$，$AC = {a}$，$BC = {b}$，$CC_1 = {h}$，"
            f"{desc}，求三棱锥 $D-A_1BC$ 的体积。"
        )
        return _build_tetra_volume(
            solid_id="right_tri_prism", template_id="rtp_ra_vol_d_a1bc",
            seed_params={"a": a, "b": b, "h": h, "ratio": c1["ratio"]},
            problem_latex=prob, coord_desc=_RTP_RA_COORD_DESC, pts=pts,
            key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
            faces=ke.faces_tri_prism(),
            given_segments=[["A1", "B"], ["A1", "C"], ["D", "A1"], ["D", "B"]],
            dots=["D"], right_angles=[{"v": "C", "a": "A", "b": "B"}], default_camera=_RTP_CAM,
            constructions=[c1], apex="D", base_pts=("A1", "B", "C"),
        )
    a, h = rng.choice([2, 4, 6]), rng.choice([2, 3, 4])
    pts = ke.regular_tri_prism(a, h)
    c1, desc = _pick_construction(rng, pts, "D", "C", "C1")
    prob = f"在正三棱柱 $ABC-A_1B_1C_1$ 中，底面边长为 ${a}$，侧棱长为 ${h}$，{desc}，求三棱锥 $A_1-BCD$ 的体积。"
    return _build_tetra_volume(
        solid_id="right_tri_prism", template_id="rtp_reg_vol_a1_bcd",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTP_REG_COORD_DESC, pts=pts,
        key_vertices=_RTP_VERTS, display_keys=_RTP_VERTS + ["D"],
        faces=ke.faces_tri_prism(),
        given_segments=[["A1", "B"], ["A1", "C"], ["A1", "D"], ["D", "B"]],
        dots=["D"], right_angles=[], default_camera=_RTP_CAM,
        constructions=[c1], apex="A1", base_pts=("B", "C", "D"),
    )


# ===================== 6. 直四棱锥 PA⊥底面 (right_quad_pyramid) =====================

_RIQP_VERTS = ["P", "A", "B", "C", "D"]
_RIQP_COORD_DESC = "以底面顶点 $A$ 为原点，$AB$、$AD$、$AP$ 分别为 $x$ 轴、$y$ 轴、$z$ 轴建立空间直角坐标系。"
_RIQP_CAM = {"az": 135, "el": 22}


def _sample_riqp(rng: random.Random):
    kind = rng.choice(["rect", "trapezoid"])
    if kind == "rect":
        lx, ly, h = rng.choice([2, 3, 4]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4])
        pts = ke.right_quad_pyramid(lx, ly, h)
        cond = f"底面 $ABCD$ 为矩形，$AB = {lx}$，$AD = {ly}$，$PA \\perp$ 平面 $ABCD$ 且 $PA = {h}$"
        ra = [{"v": "A", "a": "P", "b": "B"}, {"v": "A", "a": "P", "b": "D"}]
        return kind, {"lx": lx, "ly": ly, "h": h}, pts, cond, ra
    while True:
        ab, cd, ad, h = rng.choice([2, 4, 6]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4]), rng.choice([2, 3, 4])
        if ab != cd:
            break
    pts = ke.right_trapezoid_pyramid(ab, cd, ad, h)
    cond = (
        f"底面 $ABCD$ 为直角梯形，$AB \\parallel CD$，$AD \\perp AB$，$AB = {ab}$，$CD = {cd}$，$AD = {ad}$，"
        f"$PA \\perp$ 平面 $ABCD$ 且 $PA = {h}$"
    )
    ra = [
        {"v": "A", "a": "P", "b": "B"},
        {"v": "A", "a": "B", "b": "D"},
        {"v": "D", "a": "A", "b": "C"},
    ]
    return kind, {"ab": ab, "cd": cd, "ad": ad, "h": h}, pts, cond, ra


def tmpl_riqp_lpa(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_riqp(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求直线 $AE$ 与平面 $PCD$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="right_quad_pyramid", template_id=f"riqp_{kind}_lpa",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RIQP_COORD_DESC, pts=pts,
        key_vertices=_RIQP_VERTS, display_keys=_RIQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=ra, default_camera=_RIQP_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("P", "C", "D"),
    )


def tmpl_riqp_dihedral(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_riqp(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求平面 $EBD$ 与平面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="right_quad_pyramid", template_id=f"riqp_{kind}_dih",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RIQP_COORD_DESC, pts=pts,
        key_vertices=_RIQP_VERTS, display_keys=_RIQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=ra, default_camera=_RIQP_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "D"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_riqp_ll(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_riqp(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "D")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求异面直线 $AE$ 与 $PB$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="right_quad_pyramid", template_id=f"riqp_{kind}_ll",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RIQP_COORD_DESC, pts=pts,
        key_vertices=_RIQP_VERTS, display_keys=_RIQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=ra, default_camera=_RIQP_CAM,
        constructions=[c1], line1=("A", "E"), line2=("P", "B"),
    )


def tmpl_riqp_dist(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_riqp(rng)
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，求点 $A$ 到平面 $PBC$ 的距离。"
    return _build_point_plane_distance(
        solid_id="right_quad_pyramid", template_id=f"riqp_{kind}_dist",
        seed_params=params,
        problem_latex=prob, coord_desc=_RIQP_COORD_DESC, pts=pts,
        key_vertices=_RIQP_VERTS, display_keys=_RIQP_VERTS,
        faces=ke.faces_quad_pyramid(),
        given_segments=[],
        dots=[], right_angles=ra, default_camera=_RIQP_CAM,
        constructions=[], target_pt="A", plane_pts=("P", "B", "C"),
    )


def tmpl_riqp_vol(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_riqp(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求三棱锥 $E-ABD$ 的体积。"
    return _build_tetra_volume(
        solid_id="right_quad_pyramid", template_id=f"riqp_{kind}_vol",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RIQP_COORD_DESC, pts=pts,
        key_vertices=_RIQP_VERTS, display_keys=_RIQP_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["B", "D"], ["E", "A"], ["E", "B"], ["E", "D"]],
        dots=["E"], right_angles=ra, default_camera=_RIQP_CAM,
        constructions=[c1], apex="E", base_pts=("A", "B", "D"),
    )


# ===================== 7. 菱形底斜四棱柱 (rhombus_prism) =====================

_RHP_VERTS = ["A", "B", "C", "D", "A1", "B1", "C1", "D1"]
_RHP_COORD_DESC = (
    "连接底面菱形对角线 $AC$、$BD$ 交于中心 $O$，由 $A_1O \\perp$ 底面 $ABCD$ 且 $AC \\perp BD$，"
    "以 $O$ 为原点，$OA$、$OB$、$OA_1$ 分别为 $x$ 轴、$y$ 轴、$z$ 轴建立空间直角坐标系。"
)
_RHP_CAM = {"az": 238, "el": 22}


def _sample_rhombus_prism(rng: random.Random):
    a = rng.choice([2, 4, 6])
    h = rng.choice([2, 3, 4])
    pts = ke.oblique_rhombus_prism(a, h)
    cond = (
        f"底面 $ABCD$ 是边长为 ${a}$ 的菱形，$\\angle BAD = 60^\\circ$，"
        f"点 $A_1$ 在底面 $ABCD$ 上的射影为底面中心 $O$，且高 $A_1O = {h}$"
    )
    ra = [{"v": "O", "a": "A", "b": "B"}, {"v": "O", "a": "A1", "b": "A"}]
    base_segs = [["A1", "O"], ["A", "C"], ["B", "D"]]
    return a, h, pts, cond, ra, base_segs


def tmpl_rhp_lpa(rng: random.Random) -> dict | None:
    a, h, pts, cond, ra, base_segs = _sample_rhombus_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在斜四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求直线 $BE$ 与平面 $A_1BD$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="rhombus_prism", template_id="rhp_lpa_be_a1bd",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHP_COORD_DESC, pts=pts,
        key_vertices=_RHP_VERTS + ["O"], display_keys=_RHP_VERTS + ["O", "E"],
        faces=ke.faces_cuboid(),
        given_segments=base_segs + [["B", "E"], ["A1", "B"], ["A1", "D"]],
        dots=["O", "E"], right_angles=ra, default_camera=_RHP_CAM,
        constructions=[c1], line_pts=("B", "E"), plane_pts=("A1", "B", "D"),
    )


def tmpl_rhp_dihedral(rng: random.Random) -> dict | None:
    a, h, pts, cond, ra, base_segs = _sample_rhombus_prism(rng)
    prob = f"在斜四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，求平面 $A_1AB$ 与底面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="rhombus_prism", template_id="rhp_dih_a1ab_abcd",
        seed_params={"a": a, "h": h},
        problem_latex=prob, coord_desc=_RHP_COORD_DESC, pts=pts,
        key_vertices=_RHP_VERTS + ["O"], display_keys=_RHP_VERTS + ["O"],
        faces=ke.faces_cuboid(),
        given_segments=base_segs + [["A1", "B"]],
        dots=["O"], right_angles=ra, default_camera=_RHP_CAM,
        constructions=[], plane1_pts=("A1", "A", "B"), plane2_pts=("A", "B", "C"),
        hinge_check=("A", "B", "A1", "C"),
    )


def tmpl_rhp_ll(rng: random.Random) -> dict | None:
    a, h, pts, cond, ra, base_segs = _sample_rhombus_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在斜四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求异面直线 $A_1D$ 与 $BE$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="rhombus_prism", template_id="rhp_ll_a1d_be",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHP_COORD_DESC, pts=pts,
        key_vertices=_RHP_VERTS + ["O"], display_keys=_RHP_VERTS + ["O", "E"],
        faces=ke.faces_cuboid(),
        given_segments=base_segs + [["A1", "D"], ["B", "E"]],
        dots=["O", "E"], right_angles=ra, default_camera=_RHP_CAM,
        constructions=[c1], line1=("A1", "D"), line2=("B", "E"),
    )


def tmpl_rhp_dist(rng: random.Random) -> dict | None:
    a, h, pts, cond, ra, base_segs = _sample_rhombus_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在斜四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求点 $E$ 到平面 $A_1AB$ 的距离。"
    return _build_point_plane_distance(
        solid_id="rhombus_prism", template_id="rhp_dist_e_a1ab",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHP_COORD_DESC, pts=pts,
        key_vertices=_RHP_VERTS + ["O"], display_keys=_RHP_VERTS + ["O", "E"],
        faces=ke.faces_cuboid(),
        given_segments=base_segs + [["A1", "B"]],
        dots=["O", "E"], right_angles=ra, default_camera=_RHP_CAM,
        constructions=[c1], target_pt="E", plane_pts=("A1", "A", "B"),
    )


def tmpl_rhp_vol(rng: random.Random) -> dict | None:
    a, h, pts, cond, ra, base_segs = _sample_rhombus_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在斜四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求三棱锥 $E-A_1BD$ 的体积。"
    return _build_tetra_volume(
        solid_id="rhombus_prism", template_id="rhp_vol_e_a1bd",
        seed_params={"a": a, "h": h, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHP_COORD_DESC, pts=pts,
        key_vertices=_RHP_VERTS + ["O"], display_keys=_RHP_VERTS + ["O", "E"],
        faces=ke.faces_cuboid(),
        given_segments=base_segs + [["A1", "B"], ["A1", "D"], ["E", "A1"], ["E", "B"], ["E", "D"]],
        dots=["O", "E"], right_angles=ra, default_camera=_RHP_CAM,
        constructions=[c1], apex="E", base_pts=("A1", "B", "D"),
    )


# ===================== 8. 直角梯形直四棱柱 (trapezoid_prism) =====================

_TRP_VERTS = ["A", "B", "C", "D", "A1", "B1", "C1", "D1"]
_TRP_COORD_DESC = "以底面顶点 $A$ 为原点，$AB$、$AD$、$AA_1$ 分别为 $x$ 轴、$y$ 轴、$z$ 轴建立空间直角坐标系。"
_TRP_CAM = {"az": 132, "el": 23}


def _sample_trapezoid_prism(rng: random.Random):
    while True:
        ab = rng.choice([4, 6])
        cd = rng.choice([2, 3])
        ad = rng.choice([2, 3, 4])
        h = rng.choice([2, 3, 4])
        if ab > cd:
            break
    pts = ke.right_trapezoid_prism(ab, cd, ad, h)
    cond = (
        f"底面 $ABCD$ 为直角梯形，$AB \\parallel CD$，$\\angle BAD = 90^\\circ$，"
        f"$AB = {ab}$，$CD = {cd}$，$AD = {ad}$，侧棱 $AA_1 \\perp$ 底面 $ABCD$ 且 $AA_1 = {h}$"
    )
    ra = [
        {"v": "A", "a": "B", "b": "D"},
        {"v": "D", "a": "A", "b": "C"},
        {"v": "A", "a": "A1", "b": "B"},
    ]
    return {"ab": ab, "cd": cd, "ad": ad, "h": h}, pts, cond, ra


def tmpl_trp_lpa(rng: random.Random) -> dict | None:
    params, pts, cond, ra = _sample_trapezoid_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在直四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求直线 $AE$ 与平面 $A_1BD$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="trapezoid_prism", template_id="trp_lpa_ae_a1bd",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TRP_COORD_DESC, pts=pts,
        key_vertices=_TRP_VERTS, display_keys=_TRP_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A", "E"], ["A1", "B"], ["A1", "D"], ["B", "D"]],
        dots=["E"], right_angles=ra, default_camera=_TRP_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("A1", "B", "D"),
    )


def tmpl_trp_dihedral(rng: random.Random) -> dict | None:
    params, pts, cond, ra = _sample_trapezoid_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在直四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求平面 $EBD$ 与平面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="trapezoid_prism", template_id="trp_dih_ebd_abcd",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TRP_COORD_DESC, pts=pts,
        key_vertices=_TRP_VERTS, display_keys=_TRP_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=ra, default_camera=_TRP_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "D"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_trp_ll(rng: random.Random) -> dict | None:
    params, pts, cond, ra = _sample_trapezoid_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在直四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求异面直线 $AE$ 与 $A_1B$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="trapezoid_prism", template_id="trp_ll_ae_a1b",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TRP_COORD_DESC, pts=pts,
        key_vertices=_TRP_VERTS, display_keys=_TRP_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A", "E"], ["A1", "B"]],
        dots=["E"], right_angles=ra, default_camera=_TRP_CAM,
        constructions=[c1], line1=("A", "E"), line2=("A1", "B"),
    )


def tmpl_trp_dist(rng: random.Random) -> dict | None:
    params, pts, cond, ra = _sample_trapezoid_prism(rng)
    prob = f"在直四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，求点 $A$ 到平面 $B_1CD$ 的距离。"
    return _build_point_plane_distance(
        solid_id="trapezoid_prism", template_id="trp_dist_a_b1cd",
        seed_params=params,
        problem_latex=prob, coord_desc=_TRP_COORD_DESC, pts=pts,
        key_vertices=_TRP_VERTS, display_keys=_TRP_VERTS,
        faces=ke.faces_cuboid(),
        given_segments=[["B1", "D"], ["B1", "C"]],
        dots=[], right_angles=ra, default_camera=_TRP_CAM,
        constructions=[], target_pt="A", plane_pts=("B1", "C", "D"),
    )


def tmpl_trp_vol(rng: random.Random) -> dict | None:
    params, pts, cond, ra = _sample_trapezoid_prism(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在直四棱柱 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求三棱锥 $E-A_1BD$ 的体积。"
    return _build_tetra_volume(
        solid_id="trapezoid_prism", template_id="trp_vol_e_a1bd",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TRP_COORD_DESC, pts=pts,
        key_vertices=_TRP_VERTS, display_keys=_TRP_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A1", "B"], ["A1", "D"], ["B", "D"], ["E", "A1"], ["E", "B"], ["E", "D"]],
        dots=["E"], right_angles=ra, default_camera=_TRP_CAM,
        constructions=[c1], apex="E", base_pts=("A1", "B", "D"),
    )


# ===================== 9. 菱形底四棱锥 侧面⊥底面 (rhombus_pyramid) =====================

_RHPY_VERTS = ["P", "A", "B", "C", "D"]
_RHPY_COORD_DESC = (
    "取 $AD$ 的中点 $O$，因为底面 $ABCD$ 是 $\\angle BAD = 60^\\circ$ 的菱形，所以 $\\triangle ABD$ 为正三角形，$BO \\perp AD$；"
    "又 $PA = PD$ 且侧面 $PAD \\perp$ 底面 $ABCD$，故 $PO \\perp$ 底面 $ABCD$。"
    "以 $O$ 为原点，$OB$、$OD$、$OP$ 分别为 $x$ 轴、$y$ 轴、$z$ 轴建立空间直角坐标系。"
)
_RHPY_CAM = {"az": 130, "el": 22}


def _sample_rhombus_pyramid(rng: random.Random):
    a = rng.choice([2, 4, 6])
    if rng.choice(["equilateral", "height"]) == "equilateral":
        pts = ke.rhombus_side_perp_pyramid(a, None)
        cond = (
            f"底面 $ABCD$ 是边长为 ${a}$ 的菱形，$\\angle BAD = 60^\\circ$，"
            f"侧面 $PAD$ 为正三角形且平面 $PAD \\perp$ 底面 $ABCD$"
        )
        return "equilateral", {"a": a}, pts, cond
    h = rng.choice([2, 3, 4])
    pts = ke.rhombus_side_perp_pyramid(a, h)
    cond = (
        f"底面 $ABCD$ 是边长为 ${a}$ 的菱形，$\\angle BAD = 60^\\circ$，"
        f"平面 $PAD \\perp$ 底面 $ABCD$，$PA = PD$ 且点 $P$ 到底面 $ABCD$ 的距离为 ${h}$"
    )
    return "height", {"a": a, "h": h}, pts, cond


def tmpl_rhpy_lpa(rng: random.Random) -> dict | None:
    kind, params, pts, cond = _sample_rhombus_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求直线 $AE$ 与平面 $PBC$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="rhombus_pyramid", template_id=f"rhpy_{kind}_lpa",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHPY_COORD_DESC, pts=pts,
        key_vertices=_RHPY_VERTS, display_keys=_RHPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=[], default_camera=_RHPY_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("P", "B", "C"),
    )


def tmpl_rhpy_dihedral(rng: random.Random) -> dict | None:
    kind, params, pts, cond = _sample_rhombus_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求平面 $EBD$ 与底面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="rhombus_pyramid", template_id=f"rhpy_{kind}_dih",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHPY_COORD_DESC, pts=pts,
        key_vertices=_RHPY_VERTS, display_keys=_RHPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_RHPY_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "D"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_rhpy_ll(rng: random.Random) -> dict | None:
    kind, params, pts, cond = _sample_rhombus_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求异面直线 $AE$ 与 $PD$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="rhombus_pyramid", template_id=f"rhpy_{kind}_ll",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHPY_COORD_DESC, pts=pts,
        key_vertices=_RHPY_VERTS, display_keys=_RHPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=[], default_camera=_RHPY_CAM,
        constructions=[c1], line1=("A", "E"), line2=("P", "D"),
    )


def tmpl_rhpy_dist(rng: random.Random) -> dict | None:
    kind, params, pts, cond = _sample_rhombus_pyramid(rng)
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，求点 $A$ 到平面 $PBC$ 的距离。"
    return _build_point_plane_distance(
        solid_id="rhombus_pyramid", template_id=f"rhpy_{kind}_dist",
        seed_params=params,
        problem_latex=prob, coord_desc=_RHPY_COORD_DESC, pts=pts,
        key_vertices=_RHPY_VERTS, display_keys=_RHPY_VERTS,
        faces=ke.faces_quad_pyramid(),
        given_segments=[],
        dots=[], right_angles=[], default_camera=_RHPY_CAM,
        constructions=[], target_pt="A", plane_pts=("P", "B", "C"),
    )


def tmpl_rhpy_vol(rng: random.Random) -> dict | None:
    kind, params, pts, cond = _sample_rhombus_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求三棱锥 $E-ABD$ 的体积。"
    return _build_tetra_volume(
        solid_id="rhombus_pyramid", template_id=f"rhpy_{kind}_vol",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RHPY_COORD_DESC, pts=pts,
        key_vertices=_RHPY_VERTS, display_keys=_RHPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["B", "D"], ["E", "A"], ["E", "B"], ["E", "D"]],
        dots=["E"], right_angles=[], default_camera=_RHPY_CAM,
        constructions=[c1], apex="E", base_pts=("A", "B", "D"),
    )


# ===================== 10. 直角梯形四棱锥 侧面⊥底面 (trapezoid_pyramid) =====================

_TPY_VERTS = ["P", "A", "B", "C", "D"]
_TPY_COORD_DESC = (
    "取 $AD$ 的中点 $O$，因为 $PA = PD$ 且平面 $PAD \\perp$ 底面 $ABCD$，所以 $PO \\perp$ 底面 $ABCD$。"
    "以 $O$ 为原点，过 $O$ 平行于 $AB$ 的直线为 $x$ 轴，$OD$ 为 $y$ 轴，$OP$ 为 $z$ 轴建立空间直角坐标系。"
)
_TPY_CAM = {"az": 134, "el": 22}


def _sample_trapezoid_pyramid(rng: random.Random):
    while True:
        ab = rng.choice([4, 6])
        cd = rng.choice([2, 3, 4])
        ad = rng.choice([2, 4, 6])
        if ab != cd:
            break
    ra = [{"v": "A", "a": "B", "b": "D"}, {"v": "D", "a": "A", "b": "C"}]
    if rng.choice(["right_apd", "height"]) == "right_apd":
        h = ad // 2
        pts = ke.trapezoid_side_perp_pyramid(ab, cd, ad, h)
        cond = (
            f"底面 $ABCD$ 为直角梯形，$AB \\parallel CD$，$AD \\perp AB$，$AB = {ab}$，$CD = {cd}$，$AD = {ad}$，"
            f"侧面 $PAD \\perp$ 底面 $ABCD$，$PA = PD$ 且 $\\angle APD = 90^\\circ$"
        )
        ra = ra + [{"v": "P", "a": "A", "b": "D"}]
        return "right_apd", {"ab": ab, "cd": cd, "ad": ad, "h": h}, pts, cond, ra
    h = rng.choice([2, 3, 4])
    pts = ke.trapezoid_side_perp_pyramid(ab, cd, ad, h)
    cond = (
        f"底面 $ABCD$ 为直角梯形，$AB \\parallel CD$，$AD \\perp AB$，$AB = {ab}$，$CD = {cd}$，$AD = {ad}$，"
        f"侧面 $PAD \\perp$ 底面 $ABCD$，$PA = PD$ 且点 $P$ 到底面 $ABCD$ 的距离为 ${h}$"
    )
    return "height", {"ab": ab, "cd": cd, "ad": ad, "h": h}, pts, cond, ra


def tmpl_tpy_lpa(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_trapezoid_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求直线 $AE$ 与平面 $PBC$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="trapezoid_pyramid", template_id=f"tpy_{kind}_lpa",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TPY_COORD_DESC, pts=pts,
        key_vertices=_TPY_VERTS, display_keys=_TPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=ra, default_camera=_TPY_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("P", "B", "C"),
    )


def tmpl_tpy_dihedral(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_trapezoid_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求平面 $EBD$ 与平面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="trapezoid_pyramid", template_id=f"tpy_{kind}_dih",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TPY_COORD_DESC, pts=pts,
        key_vertices=_TPY_VERTS, display_keys=_TPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=ra, default_camera=_TPY_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "D"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_tpy_ll(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_trapezoid_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求异面直线 $AE$ 与 $PB$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="trapezoid_pyramid", template_id=f"tpy_{kind}_ll",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TPY_COORD_DESC, pts=pts,
        key_vertices=_TPY_VERTS, display_keys=_TPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["A", "E"]],
        dots=["E"], right_angles=ra, default_camera=_TPY_CAM,
        constructions=[c1], line1=("A", "E"), line2=("P", "B"),
    )


def tmpl_tpy_dist(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_trapezoid_pyramid(rng)
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，求点 $A$ 到平面 $PBC$ 的距离。"
    return _build_point_plane_distance(
        solid_id="trapezoid_pyramid", template_id=f"tpy_{kind}_dist",
        seed_params=params,
        problem_latex=prob, coord_desc=_TPY_COORD_DESC, pts=pts,
        key_vertices=_TPY_VERTS, display_keys=_TPY_VERTS,
        faces=ke.faces_quad_pyramid(),
        given_segments=[],
        dots=[], right_angles=ra, default_camera=_TPY_CAM,
        constructions=[], target_pt="A", plane_pts=("P", "B", "C"),
    )


def tmpl_tpy_vol(rng: random.Random) -> dict | None:
    kind, params, pts, cond, ra = _sample_trapezoid_pyramid(rng)
    c1, desc = _pick_construction(rng, pts, "E", "P", "C")
    prob = f"在四棱锥 $P-ABCD$ 中，{cond}，{desc}，求三棱锥 $E-ABD$ 的体积。"
    return _build_tetra_volume(
        solid_id="trapezoid_pyramid", template_id=f"tpy_{kind}_vol",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_TPY_COORD_DESC, pts=pts,
        key_vertices=_TPY_VERTS, display_keys=_TPY_VERTS + ["E"],
        faces=ke.faces_quad_pyramid(),
        given_segments=[["B", "D"], ["E", "A"], ["E", "B"], ["E", "D"]],
        dots=["E"], right_angles=ra, default_camera=_TPY_CAM,
        constructions=[c1], apex="E", base_pts=("A", "B", "D"),
    )


# ===================== 11. 正四棱台 (regular_quad_frustum) =====================

_RQF_VERTS = ["A", "B", "C", "D", "A1", "B1", "C1", "D1"]
_RQF_COORD_DESC = (
    "取下底面正方形 $ABCD$ 的中心 $O$ 为原点，过 $O$ 平行于 $AB$ 的直线为 $x$ 轴，"
    "平行于 $AD$ 的直线为 $y$ 轴，过 $O$ 竖直向上为 $z$ 轴建立空间直角坐标系。"
)
_RQF_CAM = {"az": 232, "el": 22}


def _sample_rqf(rng: random.Random):
    while True:
        a = rng.choice([4, 6])
        b = rng.choice([2, 4])
        h = rng.choice([2, 3, 4])
        if b < a:
            break
    pts = ke.regular_quad_frustum(a, b, h)
    cond = f"下底面边长 $AB = {a}$，上底面边长 $A_1B_1 = {b}$，高为 ${h}$"
    return {"a": a, "b": b, "h": h}, pts, cond


def tmpl_rqf_lpa(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rqf(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正四棱台 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求直线 $AE$ 与平面 $BB_1D_1D$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="regular_quad_frustum", template_id="rqf_lpa_ae_bb1d1d",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQF_COORD_DESC, pts=pts,
        key_vertices=_RQF_VERTS, display_keys=_RQF_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["A", "E"], ["B", "D"], ["B1", "D1"]],
        dots=["E"], right_angles=[], default_camera=_RQF_CAM,
        constructions=[c1], line_pts=("A", "E"), plane_pts=("B", "B1", "D"),
    )


def tmpl_rqf_dihedral(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rqf(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正四棱台 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求平面 $EBD$ 与底面 $ABCD$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="regular_quad_frustum", template_id="rqf_dih_ebd_abcd",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQF_COORD_DESC, pts=pts,
        key_vertices=_RQF_VERTS, display_keys=_RQF_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["E", "B"], ["E", "D"], ["B", "D"]],
        dots=["E"], right_angles=[], default_camera=_RQF_CAM,
        constructions=[c1], plane1_pts=("E", "B", "D"), plane2_pts=("A", "B", "D"),
        hinge_check=("B", "D", "E", "A"),
    )


def tmpl_rqf_ll(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rqf(rng)
    prob = f"在正四棱台 $ABCD-A_1B_1C_1D_1$ 中，{cond}，求异面直线 $A_1B$ 与 $B_1C$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="regular_quad_frustum", template_id="rqf_ll_a1b_b1c",
        seed_params=params,
        problem_latex=prob, coord_desc=_RQF_COORD_DESC, pts=pts,
        key_vertices=_RQF_VERTS, display_keys=_RQF_VERTS,
        faces=ke.faces_cuboid(),
        given_segments=[["A1", "B"], ["B1", "C"]],
        dots=[], right_angles=[], default_camera=_RQF_CAM,
        constructions=[], line1=("A1", "B"), line2=("B1", "C"),
    )


def tmpl_rqf_dist(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rqf(rng)
    prob = f"在正四棱台 $ABCD-A_1B_1C_1D_1$ 中，{cond}，求点 $A$ 到平面 $B_1CD$ 的距离。"
    return _build_point_plane_distance(
        solid_id="regular_quad_frustum", template_id="rqf_dist_a_b1cd",
        seed_params=params,
        problem_latex=prob, coord_desc=_RQF_COORD_DESC, pts=pts,
        key_vertices=_RQF_VERTS, display_keys=_RQF_VERTS,
        faces=ke.faces_cuboid(),
        given_segments=[["B1", "C"], ["B1", "D"]],
        dots=[], right_angles=[], default_camera=_RQF_CAM,
        constructions=[], target_pt="A", plane_pts=("B1", "C", "D"),
    )


def tmpl_rqf_vol(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rqf(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正四棱台 $ABCD-A_1B_1C_1D_1$ 中，{cond}，{desc}，求三棱锥 $E-ABD$ 的体积。"
    return _build_tetra_volume(
        solid_id="regular_quad_frustum", template_id="rqf_vol_e_abd",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RQF_COORD_DESC, pts=pts,
        key_vertices=_RQF_VERTS, display_keys=_RQF_VERTS + ["E"],
        faces=ke.faces_cuboid(),
        given_segments=[["B", "D"], ["E", "A"], ["E", "B"], ["E", "D"]],
        dots=["E"], right_angles=[], default_camera=_RQF_CAM,
        constructions=[c1], apex="E", base_pts=("A", "B", "D"),
    )


# ===================== 12. 正三棱台 (regular_tri_frustum) =====================

_RTF_VERTS = ["A", "B", "C", "A1", "B1", "C1"]
_RTF_COORD_DESC = (
    "取下底面正三角形 $ABC$ 的中心 $O$ 为原点，$OA$ 为 $x$ 轴，过 $O$ 平行于 $CB$ 的直线为 $y$ 轴，"
    "过 $O$ 竖直向上为 $z$ 轴建立空间直角坐标系。"
)
_RTF_CAM = {"az": 236, "el": 23}


def _sample_rtf(rng: random.Random):
    while True:
        a = rng.choice([4, 6])
        b = rng.choice([2, 3, 4])
        h = rng.choice([2, 3, 4])
        if b < a:
            break
    pts = ke.regular_tri_frustum(a, b, h)
    cond = f"下底面边长 $AB = {a}$，上底面边长 $A_1B_1 = {b}$，高为 ${h}$"
    return {"a": a, "b": b, "h": h}, pts, cond


def tmpl_rtf_lpa(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rtf(rng)
    c1, desc = _pick_construction(rng, pts, "D", "B", "C", allow_trisect=False)
    prob = f"在正三棱台 $ABC-A_1B_1C_1$ 中，{cond}，{desc}，求直线 $A_1D$ 与底面 $ABC$ 所成角的正弦值。"
    return _build_line_plane(
        solid_id="regular_tri_frustum", template_id="rtf_lpa_a1d_abc",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTF_COORD_DESC, pts=pts,
        key_vertices=_RTF_VERTS, display_keys=_RTF_VERTS + ["D"],
        faces=ke.faces_tri_prism(),
        given_segments=[["A1", "D"]],
        dots=["D"], right_angles=[], default_camera=_RTF_CAM,
        constructions=[c1], line_pts=("A1", "D"), plane_pts=("A", "B", "C"),
    )


def tmpl_rtf_dihedral(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rtf(rng)
    prob = f"在正三棱台 $ABC-A_1B_1C_1$ 中，{cond}，求平面 $A_1BC$ 与底面 $ABC$ 夹角的余弦值。"
    return _build_dihedral(
        solid_id="regular_tri_frustum", template_id="rtf_dih_a1bc_abc",
        seed_params=params,
        problem_latex=prob, coord_desc=_RTF_COORD_DESC, pts=pts,
        key_vertices=_RTF_VERTS, display_keys=_RTF_VERTS,
        faces=ke.faces_tri_prism(),
        given_segments=[["A1", "B"], ["A1", "C"]],
        dots=[], right_angles=[], default_camera=_RTF_CAM,
        constructions=[], plane1_pts=("A1", "B", "C"), plane2_pts=("A", "B", "C"),
        hinge_check=("B", "C", "A1", "A"),
    )


def tmpl_rtf_ll(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rtf(rng)
    c1, desc = _pick_construction(rng, pts, "D", "B", "C", allow_trisect=False)
    prob = f"在正三棱台 $ABC-A_1B_1C_1$ 中，{cond}，{desc}，求异面直线 $AD$ 与 $BC_1$ 所成角的余弦值。"
    return _build_line_line(
        solid_id="regular_tri_frustum", template_id="rtf_ll_ad_bc1",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTF_COORD_DESC, pts=pts,
        key_vertices=_RTF_VERTS, display_keys=_RTF_VERTS + ["D"],
        faces=ke.faces_tri_prism(),
        given_segments=[["A", "D"], ["B", "C1"]],
        dots=["D"], right_angles=[], default_camera=_RTF_CAM,
        constructions=[c1], line1=("A", "D"), line2=("B", "C1"),
    )


def tmpl_rtf_dist(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rtf(rng)
    prob = f"在正三棱台 $ABC-A_1B_1C_1$ 中，{cond}，求点 $A$ 到平面 $BCC_1B_1$ 的距离。"
    return _build_point_plane_distance(
        solid_id="regular_tri_frustum", template_id="rtf_dist_a_bcc1b1",
        seed_params=params,
        problem_latex=prob, coord_desc=_RTF_COORD_DESC, pts=pts,
        key_vertices=_RTF_VERTS, display_keys=_RTF_VERTS,
        faces=ke.faces_tri_prism(),
        given_segments=[],
        dots=[], right_angles=[], default_camera=_RTF_CAM,
        constructions=[], target_pt="A", plane_pts=("B", "C", "C1"),
    )


def tmpl_rtf_vol(rng: random.Random) -> dict | None:
    params, pts, cond = _sample_rtf(rng)
    c1, desc = _pick_construction(rng, pts, "E", "C", "C1")
    prob = f"在正三棱台 $ABC-A_1B_1C_1$ 中，{cond}，{desc}，求三棱锥 $A_1-BCE$ 的体积。"
    return _build_tetra_volume(
        solid_id="regular_tri_frustum", template_id="rtf_vol_a1_bce",
        seed_params={**params, "ratio": c1["ratio"]},
        problem_latex=prob, coord_desc=_RTF_COORD_DESC, pts=pts,
        key_vertices=_RTF_VERTS, display_keys=_RTF_VERTS + ["E"],
        faces=ke.faces_tri_prism(),
        given_segments=[["A1", "B"], ["A1", "C"], ["A1", "E"], ["E", "B"]],
        dots=["E"], right_angles=[], default_camera=_RTF_CAM,
        constructions=[c1], apex="A1", base_pts=("B", "C", "E"),
    )


# ===================== 模板注册表（12 × 5 = 60 组全覆盖） =====================

TEMPLATES: list[tuple[str, str, Callable[[random.Random], dict | None]]] = [
    ("cube", "line_plane_angle", tmpl_cube_lpa),
    ("cube", "dihedral", tmpl_cube_dihedral),
    ("cube", "line_line_angle", tmpl_cube_ll),
    ("cube", "point_plane_distance", tmpl_cube_dist),
    ("cube", "volume", tmpl_cube_vol),

    ("cuboid", "line_plane_angle", tmpl_cuboid_lpa),
    ("cuboid", "dihedral", tmpl_cuboid_dihedral),
    ("cuboid", "line_line_angle", tmpl_cuboid_ll),
    ("cuboid", "point_plane_distance", tmpl_cuboid_dist),
    ("cuboid", "volume", tmpl_cuboid_vol),

    ("regular_quad_pyramid", "line_plane_angle", tmpl_rqp_lpa),
    ("regular_quad_pyramid", "dihedral", tmpl_rqp_dihedral),
    ("regular_quad_pyramid", "line_line_angle", tmpl_rqp_ll),
    ("regular_quad_pyramid", "point_plane_distance", tmpl_rqp_dist),
    ("regular_quad_pyramid", "volume", tmpl_rqp_vol),

    ("regular_tetrahedron", "line_plane_angle", tmpl_rtet_lpa),
    ("regular_tetrahedron", "dihedral", tmpl_rtet_dihedral),
    ("regular_tetrahedron", "line_line_angle", tmpl_rtet_ll),
    ("regular_tetrahedron", "point_plane_distance", tmpl_rtet_dist),
    ("regular_tetrahedron", "volume", tmpl_rtet_vol),

    ("right_tri_prism", "line_plane_angle", tmpl_rtp_lpa),
    ("right_tri_prism", "dihedral", tmpl_rtp_dihedral),
    ("right_tri_prism", "line_line_angle", tmpl_rtp_ll),
    ("right_tri_prism", "point_plane_distance", tmpl_rtp_dist),
    ("right_tri_prism", "volume", tmpl_rtp_vol),

    ("right_quad_pyramid", "line_plane_angle", tmpl_riqp_lpa),
    ("right_quad_pyramid", "dihedral", tmpl_riqp_dihedral),
    ("right_quad_pyramid", "line_line_angle", tmpl_riqp_ll),
    ("right_quad_pyramid", "point_plane_distance", tmpl_riqp_dist),
    ("right_quad_pyramid", "volume", tmpl_riqp_vol),

    ("rhombus_prism", "line_plane_angle", tmpl_rhp_lpa),
    ("rhombus_prism", "dihedral", tmpl_rhp_dihedral),
    ("rhombus_prism", "line_line_angle", tmpl_rhp_ll),
    ("rhombus_prism", "point_plane_distance", tmpl_rhp_dist),
    ("rhombus_prism", "volume", tmpl_rhp_vol),

    ("trapezoid_prism", "line_plane_angle", tmpl_trp_lpa),
    ("trapezoid_prism", "dihedral", tmpl_trp_dihedral),
    ("trapezoid_prism", "line_line_angle", tmpl_trp_ll),
    ("trapezoid_prism", "point_plane_distance", tmpl_trp_dist),
    ("trapezoid_prism", "volume", tmpl_trp_vol),

    ("rhombus_pyramid", "line_plane_angle", tmpl_rhpy_lpa),
    ("rhombus_pyramid", "dihedral", tmpl_rhpy_dihedral),
    ("rhombus_pyramid", "line_line_angle", tmpl_rhpy_ll),
    ("rhombus_pyramid", "point_plane_distance", tmpl_rhpy_dist),
    ("rhombus_pyramid", "volume", tmpl_rhpy_vol),

    ("trapezoid_pyramid", "line_plane_angle", tmpl_tpy_lpa),
    ("trapezoid_pyramid", "dihedral", tmpl_tpy_dihedral),
    ("trapezoid_pyramid", "line_line_angle", tmpl_tpy_ll),
    ("trapezoid_pyramid", "point_plane_distance", tmpl_tpy_dist),
    ("trapezoid_pyramid", "volume", tmpl_tpy_vol),

    ("regular_quad_frustum", "line_plane_angle", tmpl_rqf_lpa),
    ("regular_quad_frustum", "dihedral", tmpl_rqf_dihedral),
    ("regular_quad_frustum", "line_line_angle", tmpl_rqf_ll),
    ("regular_quad_frustum", "point_plane_distance", tmpl_rqf_dist),
    ("regular_quad_frustum", "volume", tmpl_rqf_vol),

    ("regular_tri_frustum", "line_plane_angle", tmpl_rtf_lpa),
    ("regular_tri_frustum", "dihedral", tmpl_rtf_dihedral),
    ("regular_tri_frustum", "line_line_angle", tmpl_rtf_ll),
    ("regular_tri_frustum", "point_plane_distance", tmpl_rtf_dist),
    ("regular_tri_frustum", "volume", tmpl_rtf_vol),
]

