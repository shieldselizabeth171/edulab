/**
 * svgEngine.ts — 改编自 edulab (skills/edu-math-video/lesson/engine/figure.js & edu-math-book/renderers.js)
 * 的高中试卷风 2D 黑白矢量立体图渲染与导出引擎。
 *
 * 核心能力：
 * 1. 正交投影（平行棱严格平行，z 轴向上）；
 * 2. 凸多面体自动外法向计算与实时虚实线判别（含内部线段自动虚线）；
 * 3. 自动搜索最佳试卷视角，避免顶点重合或压线；
 * 4. 24 方向防重叠标签避让与斜体/下标试卷排版；
 * 5. 高清 PNG (3× 超采样) 与标准 XML SVG 导出。
 */

import type { CameraAngle, FigureSpec, LineWeightPreset, RenderOptions } from "./types";

type Vec3 = [number, number, number];
type Vec2 = [number, number];

const RAD = Math.PI / 180;
const EPS = 1e-4;

const sub3 = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add3 = (a: Vec3, b: Vec3): Vec3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const scale3 = (a: Vec3, s: number): Vec3 => [a[0] * s, a[1] * s, a[2] * s];
const dot3 = (a: Vec3, b: Vec3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross3 = (a: Vec3, b: Vec3): Vec3 => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const len3 = (a: Vec3): number => Math.hypot(a[0], a[1], a[2]);
const norm3 = (a: Vec3): Vec3 => {
  const l = len3(a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};
const mean3 = (arr: Vec3[]): Vec3 => {
  if (!arr.length) return [0, 0, 0];
  let x = 0;
  let y = 0;
  let z = 0;
  for (const p of arr) {
    x += p[0];
    y += p[1];
    z += p[2];
  }
  return [x / arr.length, y / arr.length, z / arr.length];
};

function segDist2(p: Vec2, a: Vec2, b: Vec2): number {
  const vx = b[0] - a[0];
  const vy = b[1] - a[1];
  const l2 = vx * vx + vy * vy;
  if (l2 < 1e-9) return Math.hypot(p[0] - a[0], p[1] - a[1]);
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / l2));
  const px = a[0] + t * vx;
  const py = a[1] + t * vy;
  return Math.hypot(p[0] - px, p[1] - py);
}

interface FaceData {
  names: string[];
  n: Vec3;
  o: Vec3;
}

interface PolyhedronModel {
  points: Record<string, Vec3>;
  centroid: Vec3;
  faces: FaceData[];
  skeletonEdges: [string, string][];
  extraSegments: [string, string][];
  diameter: number;
}

export function camBasis(az: number, el: number) {
  const a = az * RAD;
  const e = el * RAD;
  return {
    r: [Math.sin(a), -Math.cos(a), 0] as Vec3,
    up: [Math.sin(e) * Math.cos(a), Math.sin(e) * Math.sin(a), Math.cos(e)] as Vec3,
    view: [Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), -Math.sin(e)] as Vec3,
  };
}

function edgeKey(a: string, b: string): string {
  return a < b ? `${a}|${b}` : `${b}|${a}`;
}

function buildPolyhedron(figure: FigureSpec): PolyhedronModel {
  const points: Record<string, Vec3> = {};
  for (const [k, v] of Object.entries(figure.points)) {
    points[k] = [v[0], v[1], v[2]];
  }

  const faceVertexSet = new Set<string>();
  for (const face of figure.faces) {
    for (const name of face) faceVertexSet.add(name);
  }
  const hullVerts = Array.from(faceVertexSet).map((n) => points[n]);
  const centroid = mean3(hullVerts.length ? hullVerts : Object.values(points));

  const faces: FaceData[] = figure.faces.map((names) => {
    const q = names.map((n) => points[n]);
    let n = cross3(sub3(q[1], q[0]), sub3(q[2], q[0]));
    if (dot3(n, sub3(mean3(q), centroid)) < 0) {
      n = scale3(n, -1);
    }
    return { names, n: norm3(n), o: q[0] };
  });

  const seen = new Set<string>();
  const skeletonEdges: [string, string][] = [];
  for (const f of faces) {
    for (let i = 0; i < f.names.length; i++) {
      const a = f.names[i];
      const b = f.names[(i + 1) % f.names.length];
      const key = edgeKey(a, b);
      if (!seen.has(key)) {
        seen.add(key);
        skeletonEdges.push([a, b]);
      }
    }
  }

  const extraSegments: [string, string][] = [];
  for (const [a, b] of figure.given_segments || []) {
    const key = edgeKey(a, b);
    if (!seen.has(key)) {
      seen.add(key);
      extraSegments.push([a, b]);
    }
  }

  const allPts = Object.values(points);
  let diameter = 0;
  for (let i = 0; i < allPts.length; i++) {
    for (let j = i + 1; j < allPts.length; j++) {
      diameter = Math.max(diameter, len3(sub3(allPts[i], allPts[j])));
    }
  }

  return {
    points,
    centroid,
    faces,
    skeletonEdges,
    extraSegments,
    diameter: diameter || 1,
  };
}

function isHiddenSegment(model: PolyhedronModel, pa: Vec3, pb: Vec3, view: Vec3): boolean {
  if (!model.faces.length) return false;
  const onPlane = (f: FaceData, p: Vec3) => Math.abs(dot3(f.n, sub3(p, f.o))) < EPS;
  const inside = (p: Vec3) => model.faces.every((f) => dot3(f.n, sub3(p, f.o)) <= EPS);
  if (!inside(pa) || !inside(pb)) return false;
  return !model.faces.some((f) => onPlane(f, pa) && onPlane(f, pb) && dot3(f.n, view) < -EPS);
}

function isCollinearOn3DSegment(p: Vec3, a: Vec3, b: Vec3): boolean {
  const ab = sub3(b, a);
  const ap = sub3(p, a);
  const abLen = len3(ab);
  if (abLen < 1e-8) return false;
  const area = len3(cross3(ap, ab)) / abLen;
  if (area > 1e-4) return false;
  const t = dot3(ap, ab) / (abLen * abLen);
  return t >= -1e-4 && t <= 1 + 1e-4;
}

function wrapAngleDiff(a: number, b: number): number {
  return Math.abs(((((a - b + 180) % 360) + 360) % 360) - 180);
}

/**
 * 在默认视角附近的试卷常用区间内自动搜索最佳视角：
 * 避免任意两点投影重合、避免点压在非关联边上，同时保留教材典型方位感。
 */
export function findBestExamView(figure: FigureSpec): CameraAngle {
  const model = buildPolyhedron(figure);
  const def = figure.default_camera || { az: 225, el: 22 };
  const names = Object.keys(model.points);
  const allEdges = [...model.skeletonEdges, ...model.extraSegments];

  const azCandidates: number[] = [];
  for (let d = -48; d <= 48; d += 6) {
    azCandidates.push((((def.az + d) % 360) + 360) % 360);
  }
  const elCandidates = [16, 20, 22, 26, 30];

  let bestScore = -1e9;
  let best: CameraAngle = { az: Math.round(def.az), el: Math.round(def.el) };

  for (const az of azCandidates) {
    for (const el of elCandidates) {
      const B = camBasis(az, el);
      const projMap: Record<string, Vec2> = {};
      for (const n of names) {
        const q = sub3(model.points[n], model.centroid);
        projMap[n] = [dot3(q, B.r) / model.diameter, -dot3(q, B.up) / model.diameter];
      }

      let minPtDist = 1e9;
      for (let i = 0; i < names.length; i++) {
        for (let j = i + 1; j < names.length; j++) {
          const p1 = projMap[names[i]];
          const p2 = projMap[names[j]];
          minPtDist = Math.min(minPtDist, Math.hypot(p1[0] - p2[0], p1[1] - p2[1]));
        }
      }

      let minPtEdgeDist = 1e9;
      for (const n of names) {
        const pn3 = model.points[n];
        const pn2 = projMap[n];
        for (const [a, b] of allEdges) {
          if (n === a || n === b) continue;
          if (isCollinearOn3DSegment(pn3, model.points[a], model.points[b])) continue;
          minPtEdgeDist = Math.min(minPtEdgeDist, segDist2(pn2, projMap[a], projMap[b]));
        }
      }

      const azPenalty = wrapAngleDiff(az, def.az) / 48;
      const elPenalty = Math.abs(el - def.el) / 14;
      const score =
        3.6 * Math.min(minPtDist, 0.22) +
        4.2 * Math.min(minPtEdgeDist, 0.14) -
        0.14 * azPenalty -
        0.05 * elPenalty;

      if (score > bestScore) {
        bestScore = score;
        best = { az: Math.round(az), el: Math.round(el) };
      }
    }
  }

  return best;
}

function formatSvgLabel(name: string): string {
  const m = /^([A-Za-z]+)(\d+)$/.exec(name);
  if (!m) {
    return `<tspan font-style="italic">${escapeXml(name)}</tspan>`;
  }
  return `<tspan font-style="italic">${escapeXml(m[1])}</tspan><tspan dy="4" font-size="68%" font-style="normal">${escapeXml(m[2])}</tspan>`;
}

function escapeXml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function placeLabel(
  q: Vec2,
  outDir: Vec2,
  segs: [Vec2, Vec2][],
  placed: Vec2[],
  fontSize: number
): Vec2 {
  let bestScore = -1e9;
  let bestOffset: Vec2 = [fontSize * 0.95, 0];
  const radii = [fontSize * 0.92, fontSize * 1.28, fontSize * 1.65];

  for (const r of radii) {
    for (let i = 0; i < 24; i++) {
      const angle = (i * Math.PI) / 12;
      const dx = Math.cos(angle) * r;
      const dy = Math.sin(angle) * r;
      const c: Vec2 = [q[0] + dx, q[1] + dy];

      let clearance = fontSize * 1.35;
      for (const [a, b] of segs) {
        clearance = Math.min(clearance, segDist2(c, a, b));
      }
      for (const box of placed) {
        const distLabel = Math.hypot((c[0] - box[0]) * 0.72, c[1] - box[1]);
        clearance = Math.min(clearance, distLabel * 0.75);
      }

      const outwardBias = (dx / r) * outDir[0] + (dy / r) * outDir[1];
      const radiusPenalty = (r - fontSize * 0.92) * 0.34;
      const score = clearance + 3.2 * outwardBias - radiusPenalty;

      if (score > bestScore) {
        bestScore = score;
        bestOffset = [dx, dy];
      }
    }
  }
  return bestOffset;
}

const STROKE_MAP: Record<LineWeightPreset, { solid: number; dashed: number; givenSolid: number; givenDashed: number }> = {
  thin: { solid: 1.55, dashed: 1.2, givenSolid: 1.4, givenDashed: 1.15 },
  standard: { solid: 2.1, dashed: 1.6, givenSolid: 1.85, givenDashed: 1.5 },
  bold: { solid: 2.75, dashed: 2.05, givenSolid: 2.4, givenDashed: 1.9 },
};

export interface RenderedSvg {
  svgMarkup: string;
  width: number;
  height: number;
}

export function renderExamSvg(
  figure: FigureSpec,
  camera: CameraAngle,
  options: RenderOptions,
  width = 620,
  height = 500
): RenderedSvg {
  const model = buildPolyhedron(figure);
  const basis = camBasis(camera.az, camera.el);
  const pad = 62;
  const raw: Record<string, Vec2> = {};

  let x0 = Infinity;
  let x1 = -Infinity;
  let y0 = Infinity;
  let y1 = -Infinity;

  for (const [name, p] of Object.entries(model.points)) {
    const q = sub3(p, model.centroid);
    const x = dot3(q, basis.r);
    const y = -dot3(q, basis.up);
    raw[name] = [x, y];
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    y0 = Math.min(y0, y);
    y1 = Math.max(y1, y);
  }

  const spanX = x1 - x0 || 1;
  const spanY = y1 - y0 || 1;
  const s = Math.min((width - 2 * pad) / spanX, (height - 2 * pad) / spanY) * 0.94;
  const cx = (x0 + x1) / 2;
  const cy = (y0 + y1) / 2;

  const project3 = (p: Vec3): Vec2 => {
    const q = sub3(p, model.centroid);
    const x = dot3(q, basis.r);
    const y = -dot3(q, basis.up);
    return [(x - cx) * s + width / 2, (y - cy) * s + height / 2];
  };

  const screenPts: Record<string, Vec2> = {};
  for (const name of Object.keys(model.points)) {
    screenPts[name] = [(raw[name][0] - cx) * s + width / 2, (raw[name][1] - cy) * s + height / 2];
  }

  const center2: Vec2 = [width / 2, height / 2];
  const weights = STROKE_MAP[options.weight] || STROKE_MAP.standard;
  const ink = "#111827";
  const auxInk = "#1f2937";

  const hiddenLines: string[] = [];
  const solidLines: string[] = [];
  const segsForLabels: [Vec2, Vec2][] = [];

  const emitEdge = (a: string, b: string, isExtra: boolean) => {
    const pa3 = model.points[a];
    const pb3 = model.points[b];
    const pa = screenPts[a];
    const pb = screenPts[b];
    if (!pa3 || !pb3 || !pa || !pb) return;
    segsForLabels.push([pa, pb]);
    const hidden = isHiddenSegment(model, pa3, pb3, basis.view);
    const strokeW = isExtra
      ? hidden
        ? weights.givenDashed
        : weights.givenSolid
      : hidden
        ? weights.dashed
        : weights.solid;
    const strokeCol = isExtra ? auxInk : ink;
    const dashAttr = hidden ? ' stroke-dasharray="6 4"' : "";
    const lineXml = `<line x1="${pa[0].toFixed(1)}" y1="${pa[1].toFixed(1)}" x2="${pb[0].toFixed(1)}" y2="${pb[1].toFixed(1)}" stroke="${strokeCol}" stroke-width="${strokeW}" stroke-linecap="round"${dashAttr}/>`;
    if (hidden) hiddenLines.push(lineXml);
    else solidLines.push(lineXml);
  };

  for (const [a, b] of model.skeletonEdges) emitEdge(a, b, false);
  for (const [a, b] of model.extraSegments) emitEdge(a, b, true);

  // 可选直角符号（L 型小折线）
  const raXml: string[] = [];
  if (options.showRightAngles && Array.isArray(figure.right_angles)) {
    const raSize = model.diameter * 0.085;
    for (const ra of figure.right_angles) {
      const pv = model.points[ra.v];
      const pa = model.points[ra.a];
      const pb = model.points[ra.b];
      if (!pv || !pa || !pb) continue;
      const u1 = norm3(sub3(pa, pv));
      const u2 = norm3(sub3(pb, pv));
      const q1 = project3(add3(pv, scale3(u1, raSize)));
      const q2 = project3(add3(pv, add3(scale3(u1, raSize), scale3(u2, raSize))));
      const q3 = project3(add3(pv, scale3(u2, raSize)));
      raXml.push(
        `<polyline points="${q1[0].toFixed(1)},${q1[1].toFixed(1)} ${q2[0].toFixed(1)},${q2[1].toFixed(1)} ${q3[0].toFixed(1)},${q3[1].toFixed(1)}" fill="none" stroke="${ink}" stroke-width="1.35" stroke-linejoin="round" stroke-linecap="round"/>`
      );
    }
  }

  // 可选构造点实心圆点
  const dotsXml: string[] = [];
  if (options.showDots && Array.isArray(figure.dots)) {
    for (const dName of figure.dots) {
      const p = screenPts[dName];
      if (!p) continue;
      dotsXml.push(
        `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="3.3" fill="${ink}"/>`
      );
    }
  }

  // 顶点与构造点标签（按到中心距离由远及近放置，外部点优先占好位置）
  const fontSize = 20;
  const pointNames = Object.keys(screenPts).sort((a, b) => {
    const da = Math.hypot(screenPts[a][0] - center2[0], screenPts[a][1] - center2[1]);
    const db = Math.hypot(screenPts[b][0] - center2[0], screenPts[b][1] - center2[1]);
    return db - da;
  });

  const placedLabels: Vec2[] = [];
  const labelsXml: string[] = [];
  const haloAttr = options.transparentBg
    ? ""
    : ' stroke="#ffffff" stroke-width="4.2" paint-order="stroke" stroke-linejoin="round"';

  for (const name of pointNames) {
    const p = screenPts[name];
    const vx = p[0] - center2[0];
    const vy = p[1] - center2[1];
    const vLen = Math.hypot(vx, vy) || 1;
    const outDir: Vec2 = [vx / vLen, vy / vLen];
    const offset = placeLabel(p, outDir, segsForLabels, placedLabels, fontSize);
    const lx = p[0] + offset[0];
    const ly = p[1] + offset[1];
    placedLabels.push([lx, ly]);

    labelsXml.push(
      `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="'Times New Roman', 'STIX Two Text', Georgia, serif" font-size="${fontSize}" fill="${ink}"${haloAttr}>${formatSvgLabel(name)}</text>`
    );
  }

  const bgRect = options.transparentBg
    ? ""
    : `<rect x="0" y="0" width="${width}" height="${height}" fill="#ffffff"/>`;

  const svgMarkup = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">`,
    bgRect,
    `<g id="hidden-edges">${hiddenLines.join("")}</g>`,
    `<g id="right-angles">${raXml.join("")}</g>`,
    `<g id="solid-edges">${solidLines.join("")}</g>`,
    `<g id="constructed-dots">${dotsXml.join("")}</g>`,
    `<g id="vertex-labels">${labelsXml.join("")}</g>`,
    `</svg>`,
  ]
    .filter(Boolean)
    .join("\n");

  return { svgMarkup, width, height };
}

export function downloadSvg(svgMarkup: string, filename: string): void {
  const blob = new Blob([svgMarkup], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export async function downloadPng(
  svgMarkup: string,
  width: number,
  height: number,
  filename: string,
  scale = 3,
  transparentBg = false
): Promise<void> {
  const svgDataUrl = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgMarkup)}`;
  const img = new Image();
  img.width = width;
  img.height = height;

  await new Promise<void>((resolve, reject) => {
    img.onload = () => resolve();
    img.onerror = () => reject(new Error("SVG 转 PNG 加载失败"));
    img.src = svgDataUrl;
  });

  const canvas = document.createElement("canvas");
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("无法创建 2D Canvas 上下文");

  if (!transparentBg) {
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }
  ctx.scale(scale, scale);
  ctx.drawImage(img, 0, 0, width, height);

  const blob = await new Promise<Blob | null>((resolve) =>
    canvas.toBlob((b) => resolve(b), "image/png")
  );
  if (!blob) throw new Error("PNG 导出失败");

  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
