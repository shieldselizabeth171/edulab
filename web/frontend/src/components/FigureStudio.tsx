"use client";

import React, { useMemo, useRef, useState } from "react";
import { downloadPng, downloadSvg, renderExamSvg } from "@/lib/svgEngine";
import type { CameraAngle, FigureSpec, LineWeightPreset, RenderOptions } from "@/lib/types";

interface FigureStudioProps {
  figure: FigureSpec | null;
  seed: number | null;
  solidId: string;
  camera: CameraAngle;
  options: RenderOptions;
  loading: boolean;
  onCameraChange: (next: CameraAngle) => void;
  onResetBestView: () => void;
  onOptionsChange: (next: RenderOptions) => void;
  onNotify: (msg: string) => void;
}

const WEIGHT_LABELS: { id: LineWeightPreset; label: string }[] = [
  { id: "thin", label: "细" },
  { id: "standard", label: "标准" },
  { id: "bold", label: "粗" },
];

export function FigureStudio({
  figure,
  seed,
  solidId,
  camera,
  options,
  loading,
  onCameraChange,
  onResetBestView,
  onOptionsChange,
  onNotify,
}: FigureStudioProps) {
  const dragRef = useRef<{
    active: boolean;
    startX: number;
    startY: number;
    startAz: number;
    startEl: number;
  } | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const rendered = useMemo(() => {
    if (!figure) return null;
    return renderExamSvg(figure, camera, options, 620, 500);
  }, [figure, camera, options]);

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!figure) return;
    e.preventDefault();
    document.body.style.userSelect = "none";
    e.currentTarget.setPointerCapture(e.pointerId);
    dragRef.current = {
      active: true,
      startX: e.clientX,
      startY: e.clientY,
      startAz: camera.az,
      startEl: camera.el,
    };
    setIsDragging(true);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const state = dragRef.current;
    if (!state?.active) return;
    const dx = e.clientX - state.startX;
    const dy = e.clientY - state.startY;
    const nextAz = Math.round((((state.startAz - dx * 0.45) % 360) + 360) % 360);
    const nextEl = Math.round(Math.max(6, Math.min(58, state.startEl + dy * 0.35)));
    onCameraChange({ az: nextAz, el: nextEl });
  };

  const handlePointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
    document.body.style.userSelect = "";
    if (dragRef.current?.active) {
      try {
        e.currentTarget.releasePointerCapture(e.pointerId);
      } catch {
        // ignore if already released
      }
    }
    dragRef.current = null;
    setIsDragging(false);
  };

  const handleDownloadSvg = () => {
    if (!rendered) return;
    const fname = `solid-${solidId || "exam"}-${seed ?? "diagram"}.svg`;
    downloadSvg(rendered.svgMarkup, fname);
    onNotify(`已下载矢量图 ${fname}`);
  };

  const handleDownloadPng = async () => {
    if (!rendered) return;
    const fname = `solid-${solidId || "exam"}-${seed ?? "diagram"}.png`;
    try {
      await downloadPng(
        rendered.svgMarkup,
        rendered.width,
        rendered.height,
        fname,
        3,
        options.transparentBg
      );
      onNotify(`已下载高清 PNG（1860×1500）`);
    } catch (err) {
      onNotify(err instanceof Error ? err.message : "PNG 导出失败");
    }
  };

  const hasRightAngles = Boolean(figure?.right_angles?.length);
  const hasDots = Boolean(figure?.dots?.length);

  return (
    <section className="panel figure-panel" aria-label="试卷立体配图工作台">
      <div className="panel-head">
        <div>
          <h2 className="panel-title">试卷立体配图</h2>
          <p className="panel-hint">按住画面可直接旋转微调视角，虚实线自动实时重算</p>
        </div>
        <div className="angle-badge" aria-live="polite">
          方位 {camera.az}° · 俯仰 {camera.el}°
        </div>
      </div>

      <div
        id="svg-stage"
        className={`svg-stage ${options.transparentBg ? "is-transparent-preview" : ""} ${isDragging ? "is-dragging" : ""}`}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
        role="img"
        aria-label="立体几何黑白虚实线配图"
      >
        {rendered ? (
          <div
            className="svg-mount"
            dangerouslySetInnerHTML={{ __html: rendered.svgMarkup }}
          />
        ) : (
          <div className="stage-placeholder">
            {loading ? "正在生成立体图..." : "等待题目加载"}
          </div>
        )}
      </div>

      <div className="studio-controls">
        <div className="sliders-row">
          <label className="slider-field" htmlFor="az-slider">
            <span className="slider-head">
              <span>水平方位角</span>
              <strong>{camera.az}°</strong>
            </span>
            <input
              id="az-slider"
              type="range"
              min={0}
              max={359}
              step={1}
              value={camera.az}
              onChange={(e) =>
                onCameraChange({ ...camera, az: Number(e.target.value) })
              }
              disabled={!figure}
            />
          </label>

          <label className="slider-field" htmlFor="el-slider">
            <span className="slider-head">
              <span>俯仰视角</span>
              <strong>{camera.el}°</strong>
            </span>
            <input
              id="el-slider"
              type="range"
              min={6}
              max={58}
              step={1}
              value={camera.el}
              onChange={(e) =>
                onCameraChange({ ...camera, el: Number(e.target.value) })
              }
              disabled={!figure}
            />
          </label>

          <button
            id="best-view-btn"
            type="button"
            className="btn btn-subtle"
            onClick={onResetBestView}
            disabled={!figure}
          >
            自动最佳视角
          </button>
        </div>

        <div className="style-row">
          <div className="segmented-wrap" role="group" aria-label="线条粗细">
            <span className="control-label">线宽</span>
            <div className="segmented">
              {WEIGHT_LABELS.map((w) => (
                <button
                  key={w.id}
                  id={`weight-${w.id}`}
                  type="button"
                  className={`seg-btn ${options.weight === w.id ? "is-active" : ""}`}
                  onClick={() => onOptionsChange({ ...options, weight: w.id })}
                  aria-pressed={options.weight === w.id}
                >
                  {w.label}
                </button>
              ))}
            </div>
          </div>

          <div className="toggles-wrap">
            <label className="check-pill" htmlFor="bg-toggle">
              <input
                id="bg-toggle"
                type="checkbox"
                checked={options.transparentBg}
                onChange={(e) =>
                  onOptionsChange({ ...options, transparentBg: e.target.checked })
                }
              />
              <span>透明背景</span>
            </label>

            <label
              className={`check-pill ${!hasDots ? "is-muted" : ""}`}
              htmlFor="dots-toggle"
            >
              <input
                id="dots-toggle"
                type="checkbox"
                checked={options.showDots}
                onChange={(e) =>
                  onOptionsChange({ ...options, showDots: e.target.checked })
                }
              />
              <span>构造点圆点</span>
            </label>

            <label
              className={`check-pill ${!hasRightAngles ? "is-muted" : ""}`}
              htmlFor="right-angle-toggle"
            >
              <input
                id="right-angle-toggle"
                type="checkbox"
                checked={options.showRightAngles}
                onChange={(e) =>
                  onOptionsChange({
                    ...options,
                    showRightAngles: e.target.checked,
                  })
                }
              />
              <span>直角符号</span>
            </label>
          </div>
        </div>

        <div className="export-row">
          <button
            id="download-png-btn"
            type="button"
            className="btn btn-primary"
            onClick={handleDownloadPng}
            disabled={!rendered}
          >
            下载高清 PNG（3×）
          </button>
          <button
            id="download-svg-btn"
            type="button"
            className="btn btn-outline"
            onClick={handleDownloadSvg}
            disabled={!rendered}
          >
            下载矢量 SVG
          </button>
        </div>
      </div>
    </section>
  );
}
