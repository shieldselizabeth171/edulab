# 立体几何随机出题与试卷配图网站

基于 [`wy51ai/edulab`](https://github.com/wy51ai/edulab) 构建的教研出题工具：保持 `skills/` 原生技能目录零改动，由 FastAPI 复用 `skills/edu-solid-geometry/lib` 的 SymPy 确定性数学内核生成单问计算题与建系向量法解析，由 Next.js + React 前端实时渲染高中试卷风格 2D 黑白虚实线矢量图并支持高清导出。

## 目录结构

```text
web/
├── backend/
│   ├── kernel_ext.py   # 只读导入 edulab 原内核并扩展直三棱柱、直四棱锥与平底正四面体
│   ├── templates.py    # 6 种多面体 × 5 类题型（30 组参数化模板）
│   ├── generator.py    # 随机调度、is_clean 规整度过滤与一致性自检
│   └── app.py          # FastAPI 接口服务
├── frontend/           # Next.js (App Router) + React + TypeScript + Vanilla CSS + KaTeX
├── tests/
│   └── test_generator.py
├── dev.sh              # 一键并发启动前后端开发服务
└── requirements.txt
```

## 环境依赖与本地运行

### 1. 安装依赖

```bash
# 在仓库根目录执行
python3 -m pip install -r web/requirements.txt
npm --prefix web/frontend install
```

### 2. 一键启动前后端

```bash
cd web && ./dev.sh
```

- 前端页面：`http://127.0.0.1:3000`（Next.js 自动将 `/api/*` 代理到后端 `8000` 端口）
- 后端接口文档：`http://127.0.0.1:8000/docs`

### 3. 单独启动（可选）

```bash
# 终端 1：启动后端
uvicorn web.backend.app:app --reload --host 127.0.0.1 --port 8000

# 终端 2：启动前端
npm --prefix web/frontend run dev -- --hostname 127.0.0.1 --port 3000
```

## API 接口说明

- `GET /api/health`：健康检查。
- `GET /api/meta`：返回支持的 6 种几何体、5 类题型和模板统计。
- `GET /api/problem/random?solid=all&qtype=all&seed=`：
  - `solid`：`all` | `cube` | `cuboid` | `regular_quad_pyramid` | `regular_tetrahedron` | `right_tri_prism` | `right_quad_pyramid`
  - `qtype`：`all` | `line_plane_angle` | `dihedral` | `line_line_angle` | `point_plane_distance` | `volume`
  - `seed`：可选整数种子，传入相同 `(solid, qtype, seed)` 可完全复现原题与配图数据。

## 如何扩展新题型或几何体

1. **新增几何体**：在 `web/backend/kernel_ext.py` 添加数学坐标函数（$z$ 轴向上）及对应的凸多面体 `faces` 顶点序列，并在 `templates.py` 的 `SOLIDS` 列表注册。
2. **新增题型模板**：在 `web/backend/templates.py` 编写接收 `rng: random.Random` 的模板函数，复用 `_build_line_plane` / `_build_dihedral` / `_build_line_line` / `_build_point_plane_distance` / `_build_tetra_volume` 并追加到 `TEMPLATES` 注册表即可，前端会自动获得对应的自动虚实线与标签避让能力。

## 自动化测试

```bash
python3 -m unittest discover -s web/tests -v
```
