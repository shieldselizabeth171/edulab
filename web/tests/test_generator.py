#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_generator.py — 立体几何出题后端全量单元测试与不变性验证。
"""

from __future__ import annotations

import asyncio
import json
import math
import subprocess
import unittest
from pathlib import Path

import sympy as sp

from web.backend import kernel_ext as ke
from web.backend.app import app
from web.backend.generator import generate_problem, list_metadata

gk = ke.gk
REPO_ROOT = Path(__file__).resolve().parents[2]


async def _asgi_get(path: str, query_string: str = "") -> tuple[int, dict]:
    """无需外部 httpx 依赖即可完整走通 FastAPI ASGI 路由、参数校验与序列化。"""
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": query_string.encode("ascii"),
        "headers": [(b"host", b"127.0.0.1:8000")],
        "client": ("127.0.0.1", 12345),
        "server": ("127.0.0.1", 8000),
    }
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    await app(scope, receive, send)
    start = next(m for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return start["status"], json.loads(body.decode("utf-8"))


class SolidGeometryGeneratorTests(unittest.TestCase):
    def test_all_60_combinations_across_multiple_seeds(self):
        """遍历 12 种几何体 × 5 类题型共 60 个组合，每组验证 3 个不同种子。"""
        meta = list_metadata()
        self.assertEqual(len(meta["solids"]), 12)
        self.assertEqual(len(meta["qtypes"]), 5)
        self.assertGreaterEqual(meta["template_count"], 60)

        for solid in meta["solids"]:
            for qtype in meta["qtypes"]:
                for seed in (101, 202, 303):
                    with self.subTest(solid=solid["id"], qtype=qtype["id"], seed=seed):
                        prob = generate_problem(solid=solid["id"], qtype=qtype["id"], seed=seed)
                        self.assertEqual(prob["solid"], solid["id"])
                        self.assertEqual(prob["qtype"], qtype["id"])
                        self.assertEqual(prob["seed"], seed)
                        self.assertIn(prob["answer_latex"], prob["steps"][-1]["content_md"])
                        self.assertTrue(prob["problem_plain"])
                        self.assertTrue(prob["answer_plain"])
                        self.assertEqual(len(prob["steps"]), 4)

                        # 校验凸多面体半空间条件与四点面共面
                        self._assert_convex_figure(prob["figure"])

    def _assert_convex_figure(self, fig: dict):
        pts = fig["points"]
        faces = fig["faces"]
        hull_names = sorted({n for f in faces for n in f})
        self.assertGreaterEqual(len(hull_names), 4)

        # 几何中心
        cx = sum(pts[n][0] for n in hull_names) / len(hull_names)
        cy = sum(pts[n][1] for n in hull_names) / len(hull_names)
        cz = sum(pts[n][2] for n in hull_names) / len(hull_names)

        for f in faces:
            p0, p1, p2 = pts[f[0]], pts[f[1]], pts[f[2]]
            ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            norm = math.sqrt(nx * nx + ny * ny + nz * nz)
            self.assertGreater(norm, 1e-6)
            nx, ny, nz = nx / norm, ny / norm, nz / norm

            # 用面中心到体中心校正面外法向方向
            fcx = sum(pts[n][0] for n in f) / len(f)
            fcy = sum(pts[n][1] for n in f) / len(f)
            fcz = sum(pts[n][2] for n in f) / len(f)
            if nx * (fcx - cx) + ny * (fcy - cy) + nz * (fcz - cz) < 0:
                nx, ny, nz = -nx, -ny, -nz

            # 凸性校验：所有点都在外法向半空间内 (dot <= eps)
            for name, pt in pts.items():
                d = nx * (pt[0] - p0[0]) + ny * (pt[1] - p0[1]) + nz * (pt[2] - p0[2])
                self.assertLessEqual(d, 1e-7, f"点 {name} 违反凸多面体半空间条件: {d}")

            # 超过 3 顶点的面需严格共面
            for name in f[3:]:
                pt = pts[name]
                d = abs(nx * (pt[0] - p0[0]) + ny * (pt[1] - p0[1]) + nz * (pt[2] - p0[2]))
                self.assertLess(d, 1e-7, f"面 {f} 中的顶点 {name} 不共面")

    def test_deterministic_seed_reproducibility(self):
        p1 = generate_problem(solid="all", qtype="all", seed=424242)
        p2 = generate_problem(solid="all", qtype="all", seed=424242)
        self.assertEqual(p1, p2)

    def test_regular_tetrahedron_flat_matches_edulab_invariants(self):
        """平底正四面体与 edulab 原生 regular_tetrahedron 棱长、体积、二面角严格一致。"""
        edge = sp.Integer(3)
        flat = ke.regular_tetrahedron_flat(edge)
        orig = gk.regular_tetrahedron(edge)

        # 所有 6 条棱长精确等于 3
        verts = ["P", "A", "B", "C"]
        for i in range(len(verts)):
            for j in range(i + 1, len(verts)):
                d = sp.simplify((flat[verts[i]] - flat[verts[j]]).norm())
                self.assertEqual(d, edge)

        # 底面 ABC 在 z=0 平面
        for v in ("A", "B", "C"):
            self.assertEqual(flat[v][2], 0)

        # 体积一致
        vol_flat = gk.volume_tetra(flat["P"], flat["A"], flat["B"], flat["C"])
        vol_orig = gk.volume_tetra(orig["A"], orig["B"], orig["C"], orig["D"])
        self.assertEqual(sp.simplify(vol_flat - vol_orig), 0)

        # 二面角余弦均为 1/3
        dih_flat = gk.dihedral_cos(flat["B"], flat["C"], flat["P"], flat["A"])
        dih_orig = gk.dihedral_cos(orig["A"], orig["B"], orig["C"], orig["D"])
        self.assertEqual(sp.simplify(dih_flat - sp.Rational(1, 3)), 0)
        self.assertEqual(sp.simplify(dih_flat - dih_orig), 0)

    def test_new_advanced_solids_geometric_invariants(self):
        """校验新增 6 种复杂多面体的几何不变量（菱形、直角梯形、棱台、侧面垂直）。"""
        # 1. 菱形底斜四棱柱
        rhp = ke.oblique_rhombus_prism(a=4, h=3)
        for p, q in (("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")):
            self.assertEqual(sp.simplify((rhp[q] - rhp[p]).norm()), 4)
        ab, ad = rhp["B"] - rhp["A"], rhp["D"] - rhp["A"]
        self.assertEqual(sp.simplify(ab.dot(ad) / (ab.norm() * ad.norm())), sp.Rational(1, 2))
        lat = rhp["A1"] - rhp["A"]
        for b, t in (("B", "B1"), ("C", "C1"), ("D", "D1")):
            self.assertEqual(rhp[t] - rhp[b], lat)

        # 2. 直角梯形直四棱柱
        trp = ke.right_trapezoid_prism(ab=6, cd=2, ad=3, h=4)
        self.assertEqual(sp.simplify((trp["B"] - trp["A"]).dot(trp["D"] - trp["A"])), 0)
        self.assertEqual(sp.simplify((trp["C"] - trp["D"]).dot(trp["D"] - trp["A"])), 0)

        # 3. 菱形底四棱锥 (侧面 PAD 为正三角形且垂直底面)
        rhpy = ke.rhombus_side_perp_pyramid(a=4, h=None)
        self.assertEqual(sp.simplify((rhpy["P"] - rhpy["A"]).norm()), 4)
        self.assertEqual(sp.simplify((rhpy["P"] - rhpy["D"]).norm()), 4)
        n_pad = gk.normal_from_points(rhpy["P"], rhpy["A"], rhpy["D"])
        n_base = gk.normal_from_points(rhpy["A"], rhpy["B"], rhpy["D"])
        self.assertEqual(sp.simplify(n_pad.dot(n_base)), 0)

        # 4. 直角梯形四棱锥 (∠APD = 90°)
        tpy = ke.trapezoid_side_perp_pyramid(ab=6, cd=2, ad=4, h=2)
        self.assertEqual(sp.simplify((tpy["A"] - tpy["P"]).dot(tpy["D"] - tpy["P"])), 0)

        # 5. 正四棱台
        rqf = ke.regular_quad_frustum(a=6, b=2, h=3)
        self.assertEqual(sp.simplify((rqf["B"] - rqf["A"]).norm()), 6)
        self.assertEqual(sp.simplify((rqf["B1"] - rqf["A1"]).norm()), 2)
        self.assertEqual(sp.simplify((rqf["B1"] - rqf["A1"]) * 3 - (rqf["B"] - rqf["A"])), gk.V(0, 0, 0))

        # 6. 正三棱台
        rtf = ke.regular_tri_frustum(a=6, b=2, h=3)
        self.assertEqual(sp.simplify((rtf["B"] - rtf["A"]).norm()), 6)
        self.assertEqual(sp.simplify((rtf["B1"] - rtf["A1"]).norm()), 2)
        self.assertEqual(sp.simplify((rtf["B1"] - rtf["A1"]) * 3 - (rtf["B"] - rtf["A"])), gk.V(0, 0, 0))

    def test_plain_text_formatting(self):
        self.assertEqual(ke.plain_expr(sp.sqrt(6) / 3), "√6/3")
        self.assertEqual(ke.plain_expr(2 * sp.sqrt(22) / 11), "2√22/11")
        self.assertEqual(ke.plain_expr(sp.Rational(4, 3)), "4/3")
        self.assertEqual(
            ke.strip_latex_to_plain(r"在直四棱锥 $P-ABCD$ 中，$PA \perp$ 平面 $ABCD$，$AA_1 = 2$。"),
            "在直四棱锥 P-ABCD 中，PA ⊥ 平面 ABCD，AA₁ = 2。",
        )

    def test_fastapi_endpoints_and_group_filters(self):
        status, body = asyncio.run(_asgi_get("/api/health"))
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

        status, meta = asyncio.run(_asgi_get("/api/meta"))
        self.assertEqual(status, 200)
        self.assertEqual(len(meta["solids"]), 12)

        status, prob = asyncio.run(_asgi_get("/api/problem/random", "solid=right_tri_prism&qtype=dihedral&seed=777"))
        self.assertEqual(status, 200)
        self.assertEqual(prob["solid"], "right_tri_prism")
        self.assertEqual(prob["qtype"], "dihedral")
        self.assertEqual(prob["seed"], 777)

        # 验证 advanced / basic 分组筛选
        adv_ids = {s["id"] for s in meta["solids"] if s["group"] == "advanced"}
        basic_ids = {s["id"] for s in meta["solids"] if s["group"] == "basic"}
        for seed in (11, 22, 33, 44):
            status, adv_prob = asyncio.run(_asgi_get("/api/problem/random", f"solid=advanced&seed={seed}"))
            self.assertEqual(status, 200)
            self.assertIn(adv_prob["solid"], adv_ids)

            status, bas_prob = asyncio.run(_asgi_get("/api/problem/random", f"solid=basic&seed={seed}"))
            self.assertEqual(status, 200)
            self.assertIn(bas_prob["solid"], basic_ids)

        status, err = asyncio.run(_asgi_get("/api/problem/random", "solid=invalid_solid"))
        self.assertEqual(status, 400)
        self.assertIn("detail", err)

    def test_skills_directory_untouched(self):
        res = subprocess.run(
            ["git", "status", "--porcelain", "skills/"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(res.stdout.strip(), "", f"skills/ 目录不应被修改:\n{res.stdout}")


if __name__ == "__main__":
    unittest.main()
