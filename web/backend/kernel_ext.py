#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kernel_ext.py — 只读复用 skills/edu-solid-geometry/lib 下的 SymPy 确定性计算内核，
并扩展高中高频几何体坐标、凸多面体完整面拓扑、分点构造与文本/LaTeX 格式化工具。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Iterable

import sympy as sp

EDULAB_LIB = Path(__file__).resolve().parents[2] / "skills" / "edu-solid-geometry" / "lib"
if str(EDULAB_LIB) not in sys.path:
    sys.path.insert(0, str(EDULAB_LIB))

import geometry_kernel as gk  # noqa: E402
import bodies  # noqa: E402


# ===================== 扩展几何体坐标库（数学坐标，z 轴向上） =====================

def regular_tetrahedron_flat(edge=2):
    """平底摆放的正四面体 P-ABC：底面正三角形 ABC 置于 z=0，BC 中点为原点，A 在 +x 轴。

    与 gk.regular_tetrahedron(edge) 具有完全相同的棱长、体积与二面角，
    但底面水平摆放更符合高中数学试卷立体配图观感。
    """
    a = sp.sympify(edge)
    return {
        "A": gk.V(a * sp.sqrt(3) / 2, 0, 0),
        "B": gk.V(0, -a / 2, 0),
        "C": gk.V(0, a / 2, 0),
        "P": gk.V(a * sp.sqrt(3) / 6, 0, a * sp.sqrt(6) / 3),
    }


def right_tri_prism_right_angle(a=2, b=2, h=2):
    """直三棱柱 ABC-A1B1C1（底面 ∠ACB = 90°）：C 为原点，CA 沿 x 轴，CB 沿 y 轴，CC1 沿 z 轴。"""
    a, b, h = sp.sympify(a), sp.sympify(b), sp.sympify(h)
    return {
        "C": gk.V(0, 0, 0),
        "A": gk.V(a, 0, 0),
        "B": gk.V(0, b, 0),
        "C1": gk.V(0, 0, h),
        "A1": gk.V(a, 0, h),
        "B1": gk.V(0, b, h),
    }


def regular_tri_prism(a=2, h=2):
    """正三棱柱 ABC-A1B1C1：BC 中点 O 为原点，OA 沿 x 轴，OB 沿 y 轴，竖棱沿 z 轴。"""
    a, h = sp.sympify(a), sp.sympify(h)
    half = a / 2
    xa = a * sp.sqrt(3) / 2
    return {
        "A": gk.V(xa, 0, 0),
        "B": gk.V(0, half, 0),
        "C": gk.V(0, -half, 0),
        "A1": gk.V(xa, 0, h),
        "B1": gk.V(0, half, h),
        "C1": gk.V(0, -half, h),
    }


def right_quad_pyramid(lx=2, ly=2, h=2):
    """直四棱锥 P-ABCD（矩形底面，PA ⊥ 底面 ABCD）：A 为原点，AB 沿 x，AD 沿 y，AP 沿 z。"""
    lx, ly, h = sp.sympify(lx), sp.sympify(ly), sp.sympify(h)
    return {
        "A": gk.V(0, 0, 0),
        "B": gk.V(lx, 0, 0),
        "C": gk.V(lx, ly, 0),
        "D": gk.V(0, ly, 0),
        "P": gk.V(0, 0, h),
    }


def right_trapezoid_pyramid(ab=4, cd=2, ad=2, h=2):
    """直四棱锥 P-ABCD（直角梯形底面，PA ⊥ 底面 ABCD，AB ∥ CD，AD ⊥ AB）。"""
    ab, cd, ad, h = sp.sympify(ab), sp.sympify(cd), sp.sympify(ad), sp.sympify(h)
    return {
        "A": gk.V(0, 0, 0),
        "B": gk.V(ab, 0, 0),
        "D": gk.V(0, ad, 0),
        "C": gk.V(cd, ad, 0),
        "P": gk.V(0, 0, h),
    }


def oblique_rhombus_prism(a=2, h=2):
    """菱形底斜四棱柱 ABCD-A1B1C1D1：底面为边长 a、∠BAD=60° 的菱形，中心 O 为原点，A1 在底面射影为 O。"""
    a, h = sp.sympify(a), sp.sympify(h)
    hx = a * sp.sqrt(3) / 2
    hy = a / 2
    return {
        "O": gk.V(0, 0, 0),
        "A": gk.V(hx, 0, 0),
        "B": gk.V(0, hy, 0),
        "C": gk.V(-hx, 0, 0),
        "D": gk.V(0, -hy, 0),
        "A1": gk.V(0, 0, h),
        "B1": gk.V(-hx, hy, h),
        "C1": gk.V(-2 * hx, 0, h),
        "D1": gk.V(-hx, -hy, h),
    }


def right_trapezoid_prism(ab=4, cd=2, ad=2, h=2):
    """直角梯形直四棱柱 ABCD-A1B1C1D1：AB ∥ CD，∠BAD = 90°，侧棱 AA1 ⊥ 底面 ABCD。"""
    ab, cd, ad, h = sp.sympify(ab), sp.sympify(cd), sp.sympify(ad), sp.sympify(h)
    return {
        "A": gk.V(0, 0, 0),
        "B": gk.V(ab, 0, 0),
        "C": gk.V(cd, ad, 0),
        "D": gk.V(0, ad, 0),
        "A1": gk.V(0, 0, h),
        "B1": gk.V(ab, 0, h),
        "C1": gk.V(cd, ad, h),
        "D1": gk.V(0, ad, h),
    }


def rhombus_side_perp_pyramid(a=2, h=None):
    """菱形底四棱锥 P-ABCD（侧面 PAD ⊥ 底面 ABCD）：底面 ∠BAD=60°，AD 中点 O 为原点，h=None 时取 △PAD 为正三角形。"""
    a = sp.sympify(a)
    hz = a * sp.sqrt(3) / 2 if h is None else sp.sympify(h)
    bx = a * sp.sqrt(3) / 2
    return {
        "O": gk.V(0, 0, 0),
        "A": gk.V(0, -a / 2, 0),
        "D": gk.V(0, a / 2, 0),
        "B": gk.V(bx, 0, 0),
        "C": gk.V(bx, a, 0),
        "P": gk.V(0, 0, hz),
    }


def trapezoid_side_perp_pyramid(ab=4, cd=2, ad=2, h=2):
    """直角梯形四棱锥 P-ABCD（侧面 PAD ⊥ 底面 ABCD）：PA=PD，AD ⊥ AB，AD 中点 O 为原点。"""
    ab, cd, ad, h = sp.sympify(ab), sp.sympify(cd), sp.sympify(ad), sp.sympify(h)
    return {
        "O": gk.V(0, 0, 0),
        "A": gk.V(0, -ad / 2, 0),
        "D": gk.V(0, ad / 2, 0),
        "B": gk.V(ab, -ad / 2, 0),
        "C": gk.V(cd, ad / 2, 0),
        "P": gk.V(0, 0, h),
    }


def regular_quad_frustum(a=4, b=2, h=2):
    """正四棱台 ABCD-A1B1C1D1：下底边长 a，上底边长 b (b<a)，高 h，下底中心为原点。"""
    a, b, h = sp.sympify(a), sp.sympify(b), sp.sympify(h)
    ha, hb = a / 2, b / 2
    return {
        "A": gk.V(-ha, -ha, 0),
        "B": gk.V(ha, -ha, 0),
        "C": gk.V(ha, ha, 0),
        "D": gk.V(-ha, ha, 0),
        "A1": gk.V(-hb, -hb, h),
        "B1": gk.V(hb, -hb, h),
        "C1": gk.V(hb, hb, h),
        "D1": gk.V(-hb, hb, h),
    }


def regular_tri_frustum(a=4, b=2, h=2):
    """正三棱台 ABC-A1B1C1：下底边长 a，上底边长 b (b<a)，高 h，下底中心 O 为原点，OA 沿 +x 轴。"""
    a, b, h = sp.sympify(a), sp.sympify(b), sp.sympify(h)
    return {
        "A": gk.V(a * sp.sqrt(3) / 3, 0, 0),
        "B": gk.V(-a * sp.sqrt(3) / 6, a / 2, 0),
        "C": gk.V(-a * sp.sqrt(3) / 6, -a / 2, 0),
        "A1": gk.V(b * sp.sqrt(3) / 3, 0, h),
        "B1": gk.V(-b * sp.sqrt(3) / 6, b / 2, h),
        "C1": gk.V(-b * sp.sqrt(3) / 6, -b / 2, h),
    }


# ===================== 构造点工具 =====================

def lerp_point(p1, p2, num, den):
    """在线段 p1-p2 上按精确有理比 r = num/den 取点：P = (1-r)*p1 + r*p2。"""
    r = sp.Rational(num, den)
    return sp.simplify((1 - r) * p1 + r * p2)


# ===================== 凸多面体完整面拓扑（供自动虚实线使用） =====================

def faces_cuboid():
    return [
        ["A", "B", "C", "D"],
        ["A1", "B1", "C1", "D1"],
        ["A", "B", "B1", "A1"],
        ["B", "C", "C1", "B1"],
        ["C", "D", "D1", "C1"],
        ["D", "A", "A1", "D1"],
    ]


def faces_quad_pyramid():
    return [
        ["A", "B", "C", "D"],
        ["P", "A", "B"],
        ["P", "B", "C"],
        ["P", "C", "D"],
        ["P", "D", "A"],
    ]


def faces_tri_pyramid():
    return [
        ["A", "B", "C"],
        ["P", "A", "B"],
        ["P", "B", "C"],
        ["P", "C", "A"],
    ]


def faces_tri_prism():
    return [
        ["A", "B", "C"],
        ["A1", "B1", "C1"],
        ["A", "B", "B1", "A1"],
        ["B", "C", "C1", "B1"],
        ["C", "A", "A1", "C1"],
    ]


# ===================== 坐标导出与公式/文本格式化 =====================

def to_float_points(points: dict, keys: Iterable[str] | None = None) -> dict[str, list[float]]:
    """导出数学坐标系浮点坐标 [x, y, z]（z 轴向上），供前端正交投影引擎使用。"""
    chosen = list(points.keys()) if keys is None else list(keys)
    out = {}
    for k in chosen:
        v = points[k]
        out[k] = [float(sp.N(v[0], 15)), float(sp.N(v[1], 15)), float(sp.N(v[2], 15))]
    return out


_SUB_DIGITS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def tex_pt_name(name: str) -> str:
    """将顶点名转为 LaTeX 格式，如 A1 -> A_1。"""
    return re.sub(r"^([A-Za-z]+)(\d+)$", r"\1_\2", name)


def plain_pt_name(name: str) -> str:
    """将顶点名转为 Unicode 下标格式，如 A1 -> A₁。"""
    m = re.match(r"^([A-Za-z]+)(\d+)$", name)
    if not m:
        return name
    return m.group(1) + m.group(2).translate(_SUB_DIGITS)


def _format_rad_term(coeff: sp.Integer, radicand: int) -> str:
    """格式化 coeff * sqrt(radicand)，保证 coeff > 0。"""
    if radicand == 1:
        return str(int(coeff))
    if coeff == 1:
        return f"√{radicand}"
    return f"{int(coeff)}√{radicand}"


def _expr_to_plain_no_wrap(expr: sp.Expr) -> tuple[str, bool]:
    """将简化后的 SymPy 表达式转换为可读纯文本，返回 (文本, 是否为顶层加减法)。"""
    e = sp.radsimp(sp.simplify(expr))
    if e.is_Integer:
        return str(int(e)), False
    if e.is_Rational:
        return f"{int(e.p)}/{int(e.q)}", False

    if isinstance(e, sp.Pow) and e.exp == sp.Rational(1, 2):
        inner, is_sum = _expr_to_plain_no_wrap(e.base)
        return (f"√({inner})" if is_sum else f"√{inner}"), False

    if isinstance(e, sp.Mul):
        num, den = sp.fraction(e)
        num_str, num_sum = _format_numerator_plain(num)
        if den == 1:
            return num_str, num_sum
        den_str, den_sum = _expr_to_plain_no_wrap(den)
        left = f"({num_str})" if num_sum else num_str
        right = f"({den_str})" if (den_sum or "/" in den_str or "*" in den_str) else den_str
        return f"{left}/{right}", False

    if isinstance(e, sp.Add):
        terms = []
        for idx, arg in enumerate(e.as_ordered_terms()):
            neg = arg.could_extract_minus_sign()
            abs_arg = -arg if neg else arg
            s, _ = _expr_to_plain_no_wrap(abs_arg)
            if idx == 0:
                terms.append(f"-{s}" if neg else s)
            else:
                terms.append(f" - {s}" if neg else f" + {s}")
        return "".join(terms), True

    # 兜底：使用 sympy str 并替换 sqrt
    s = str(e).replace("sqrt(", "√(")
    return s, False


def _format_numerator_plain(num: sp.Expr) -> tuple[str, bool]:
    if num.is_Integer:
        return str(int(num)), False
    if isinstance(num, sp.Add):
        return _expr_to_plain_no_wrap(num)
    if isinstance(num, sp.Pow) and num.exp == sp.Rational(1, 2):
        return _expr_to_plain_no_wrap(num)
    if isinstance(num, sp.Mul):
        sign = ""
        if num.could_extract_minus_sign():
            sign = "-"
            num = -num
        coeff = sp.Integer(1)
        rad = 1
        others = []
        for arg in num.as_ordered_factors():
            if arg.is_Integer:
                coeff *= arg
            elif isinstance(arg, sp.Pow) and arg.exp == sp.Rational(1, 2) and arg.base.is_Integer:
                rad *= int(arg.base)
            else:
                others.append(_expr_to_plain_no_wrap(arg)[0])
        if not others:
            return sign + _format_rad_term(coeff, rad), False
        parts = []
        if coeff != 1:
            parts.append(str(int(coeff)))
        if rad != 1:
            parts.append(f"√{rad}")
        parts.extend(others)
        return sign + "*".join(parts), False
    return _expr_to_plain_no_wrap(num)


def plain_expr(expr: sp.Expr) -> str:
    """将 SymPy 精确表达式转为易读的 Unicode 纯文本（如 √6/3、2√22/11）。"""
    text, _ = _expr_to_plain_no_wrap(expr)
    return text


def _replace_brace_cmd(text: str, cmd: str, formatter) -> str:
    """安全替换带一层花括号的 LaTeX 命令，如 \\frac{a}{b} 或 \\sqrt{x}。"""
    pattern = "\\" + cmd
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith(pattern, i):
            j = i + len(pattern)
            while j < n and text[j] == " ":
                j += 1
            if j < n and text[j] == "{":
                args = []
                cur = j
                ok = True
                expected_args = 2 if cmd == "frac" else 1
                for _ in range(expected_args):
                    while cur < n and text[cur] == " ":
                        cur += 1
                    if cur >= n or text[cur] != "{":
                        ok = False
                        break
                    depth = 0
                    start = cur + 1
                    end = -1
                    while cur < n:
                        if text[cur] == "{":
                            depth += 1
                        elif text[cur] == "}":
                            depth -= 1
                            if depth == 0:
                                end = cur
                                cur += 1
                                break
                        cur += 1
                    if end == -1:
                        ok = False
                        break
                    args.append(text[start:end])
                if ok:
                    out.append(formatter(*args))
                    i = cur
                    continue
        out.append(text[i])
        i += 1
    return "".join(out)


def strip_latex_to_plain(text: str) -> str:
    """将含 LaTeX 数学定界符的题干或文本转为干净可读的纯文本。"""
    s = text.replace("$$", "").replace("$", "")
    # 多次展开嵌套 \frac / \dfrac / \sqrt
    s = s.replace(r"\dfrac", r"\frac")
    for _ in range(3):
        s = _replace_brace_cmd(s, "frac", lambda a, b: f"({a})/({b})" if ("+" in a or "-" in a or " " in a.strip()) else f"{a}/{b}")
        s = _replace_brace_cmd(s, "sqrt", lambda a: f"√({a})" if ("+" in a or "-" in a or "/" in a) else f"√{a}")
        s = _replace_brace_cmd(s, "vec", lambda a: f"向量{a}")
    replacements = [
        (r"\perp", "⊥"),
        (r"\parallel", "∥"),
        (r"\angle", "∠"),
        (r"\triangle", "△"),
        (r"\cdot", "·"),
        (r"\times", "×"),
        (r"\sin", "sin"),
        (r"\cos", "cos"),
        (r"\theta", "θ"),
        (r"\quad", " "),
        (r"\left", ""),
        (r"\right", ""),
        (r"\,", ""),
        (r"^\circ", "°"),
        (r"\circ", "°"),
    ]
    for src, dst in replacements:
        s = s.replace(src, dst)
    # A_1 -> A₁
    s = re.sub(r"([A-Za-z]+)_(\d+)", lambda m: m.group(1) + m.group(2).translate(_SUB_DIGITS), s)
    # 清理简单分数括号如 (√2)/(2) -> √2/2
    s = re.sub(r"\(([^()+\-\s]+)\)/\(([^()+\-\s]+)\)", r"\1/\2", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()
