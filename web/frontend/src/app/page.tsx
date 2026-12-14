"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { FigureStudio } from "@/components/FigureStudio";
import { FilterBar } from "@/components/FilterBar";
import { ProblemPanel } from "@/components/ProblemPanel";
import { fetchMeta, fetchRandomProblem } from "@/lib/api";
import { findBestExamView } from "@/lib/svgEngine";
import type {
  CameraAngle,
  MetaPayload,
  ProblemPayload,
  RenderOptions,
} from "@/lib/types";

export default function HomePage() {
  const [meta, setMeta] = useState<MetaPayload | null>(null);
  const [selectedSolid, setSelectedSolid] = useState("advanced");
  const [selectedQtype, setSelectedQtype] = useState("all");
  const [seedInput, setSeedInput] = useState("");
  const [problem, setProblem] = useState<ProblemPayload | null>(null);
  const [camera, setCamera] = useState<CameraAngle>({ az: 225, el: 22 });
  const [options, setOptions] = useState<RenderOptions>({
    weight: "standard",
    transparentBg: false,
    showDots: true,
    showRightAngles: true,
  });
  const [showSolution, setShowSolution] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const toastTimerRef = useRef<number | null>(null);
  const requestSeqRef = useRef(0);

  const notify = useCallback((msg: string) => {
    setToast(msg);
    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => {
      setToast(null);
    }, 2400);
  }, []);

  const loadProblem = useCallback(
    async (solid: string, qtype: string, seed?: number | null) => {
      const seq = ++requestSeqRef.current;
      setLoading(true);
      setError(null);
      try {
        const data = await fetchRandomProblem({ solid, qtype, seed });
        if (seq !== requestSeqRef.current) return;
        setProblem(data);
        setSeedInput(String(data.seed));
        setCamera(findBestExamView(data.figure));
      } catch (err) {
        if (seq !== requestSeqRef.current) return;
        setError(err instanceof Error ? err.message : "加载题目失败");
      } finally {
        if (seq === requestSeqRef.current) {
          setLoading(false);
        }
      }
    },
    []
  );

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const metaData = await fetchMeta();
        if (active) setMeta(metaData);
      } catch {
        // 即使元数据慢一步，抽题仍可工作
      }
      if (active) {
        await loadProblem("advanced", "all", null);
      }
    })();
    return () => {
      active = false;
      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, [loadProblem]);

  const handleGenerateRandom = useCallback(() => {
    loadProblem(selectedSolid, selectedQtype, null);
  }, [loadProblem, selectedSolid, selectedQtype]);

  const handleSolidChange = (nextSolid: string) => {
    setSelectedSolid(nextSolid);
    loadProblem(nextSolid, selectedQtype, null);
  };

  const handleQtypeChange = (nextQtype: string) => {
    setSelectedQtype(nextQtype);
    loadProblem(selectedSolid, nextQtype, null);
  };

  const handleApplySeed = () => {
    const parsed = Number.parseInt(seedInput.trim(), 10);
    if (!Number.isFinite(parsed)) {
      notify("请输入有效的整数种子");
      return;
    }
    loadProblem(selectedSolid, selectedQtype, parsed);
  };

  const handleResetBestView = () => {
    if (!problem) return;
    setCamera(findBestExamView(problem.figure));
    notify("已定位到自动最佳试卷视角");
  };

  // 快捷键 R 生成新题（避免在输入框或下拉框内误触）
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key !== "r" && e.key !== "R") return;
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      e.preventDefault();
      handleGenerateRandom();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handleGenerateRandom]);

  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="brand-group">
          <h1 className="site-title">立体几何出题与配图台</h1>
          <p className="site-subtitle">
            基于 edulab SymPy 内核精确计算 · 高中试卷黑白虚实线矢量配图
          </p>
        </div>
        <div className="header-status" aria-live="polite">
          {toast && <span className="toast-pill">{toast}</span>}
        </div>
      </header>

      <FilterBar
        solids={meta?.solids ?? []}
        qtypes={meta?.qtypes ?? []}
        selectedSolid={selectedSolid}
        selectedQtype={selectedQtype}
        seedInput={seedInput}
        loading={loading}
        onSolidChange={handleSolidChange}
        onQtypeChange={handleQtypeChange}
        onSeedInputChange={setSeedInput}
        onGenerateRandom={handleGenerateRandom}
        onApplySeed={handleApplySeed}
      />

      {error && (
        <div id="error-banner" className="error-banner" role="alert">
          <span>{error}</span>
          <button
            type="button"
            className="btn btn-outline btn-compact"
            onClick={handleGenerateRandom}
          >
            重试
          </button>
        </div>
      )}

      <main className="workspace-grid">
        <FigureStudio
          figure={problem?.figure ?? null}
          seed={problem?.seed ?? null}
          solidId={problem?.solid ?? "exam"}
          camera={camera}
          options={options}
          loading={loading}
          onCameraChange={setCamera}
          onResetBestView={handleResetBestView}
          onOptionsChange={setOptions}
          onNotify={notify}
        />

        <ProblemPanel
          problem={problem}
          showSolution={showSolution}
          loading={loading}
          onToggleSolution={() => setShowSolution((prev) => !prev)}
          onNotify={notify}
        />
      </main>
    </div>
  );
}
