"use client";

import React from "react";
import { MathText } from "./MathText";
import type { ProblemPayload } from "@/lib/types";

interface ProblemPanelProps {
  problem: ProblemPayload | null;
  showSolution: boolean;
  loading: boolean;
  onToggleSolution: () => void;
  onNotify: (msg: string) => void;
}

async function copyText(text: string): Promise<boolean> {
  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // fall back to textarea copy below
    }
  }
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.position = "fixed";
  ta.style.left = "-9999px";
  document.body.appendChild(ta);
  ta.focus();
  ta.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {
    ok = false;
  }
  document.body.removeChild(ta);
  return ok;
}

export function ProblemPanel({
  problem,
  showSolution,
  loading,
  onToggleSolution,
  onNotify,
}: ProblemPanelProps) {
  const handleCopyPlain = async () => {
    if (!problem) return;
    const ok = await copyText(problem.problem_plain);
    onNotify(ok ? "已复制纯文本题干" : "复制失败，请手动选中复制");
  };

  const handleCopyLatex = async () => {
    if (!problem) return;
    const ok = await copyText(problem.problem_latex);
    onNotify(ok ? "已复制 LaTeX 题干" : "复制失败，请手动选中复制");
  };

  const handleCopyMarkdown = async () => {
    if (!problem) return;
    const ok = await copyText(problem.solution_markdown);
    onNotify(ok ? "已复制完整题目与解析（Markdown）" : "复制失败，请手动选中复制");
  };

  if (!problem) {
    return (
      <section className="panel problem-panel" aria-label="题目与建系解析">
        <div className="panel-placeholder">
          {loading ? "正在由 SymPy 内核计算生成题目..." : "暂无题目数据"}
        </div>
      </section>
    );
  }

  return (
    <section className="panel problem-panel" aria-label="题目与建系解析">
      <div className="problem-block">
        <div className="meta-row">
          <div className="meta-tags">
            <span className="tag">{problem.solid_label}</span>
            <span className="tag tag-muted">{problem.qtype_label}</span>
            <span className="tag tag-mono">#{problem.seed}</span>
          </div>
          <div className="copy-group">
            <button
              id="copy-plain-btn"
              type="button"
              className="btn btn-subtle btn-compact"
              onClick={handleCopyPlain}
            >
              复制纯文本
            </button>
            <button
              id="copy-latex-btn"
              type="button"
              className="btn btn-subtle btn-compact"
              onClick={handleCopyLatex}
            >
              复制 LaTeX
            </button>
          </div>
        </div>

        <div id="problem-statement" className="problem-statement">
          <MathText text={problem.problem_latex} />
        </div>
      </div>

      <div className="solution-toolbar">
        <button
          id="toggle-solution-btn"
          type="button"
          className="btn btn-outline"
          onClick={onToggleSolution}
          aria-expanded={showSolution}
        >
          {showSolution ? "隐藏答案与解析" : "展开答案与解析"}
        </button>

        <button
          id="copy-markdown-btn"
          type="button"
          className="btn btn-subtle"
          onClick={handleCopyMarkdown}
        >
          复制完整解析 (Markdown)
        </button>
      </div>

      {showSolution && (
        <div id="solution-region" className="solution-region">
          <div className="answer-banner">
            <div className="answer-meta">
              <span className="answer-kicker">标准答案</span>
              <span className="answer-desc">{problem.answer_label}</span>
            </div>
            <div id="answer-value" className="answer-box">
              <MathText text={`$${problem.answer_latex}$`} />
            </div>
          </div>

          <ol className="steps-list">
            {problem.steps.map((step, idx) => (
              <li key={idx} className="step-item">
                <div className="step-header">
                  <span className="step-num">步骤 {idx + 1}</span>
                  <h3 className="step-title">
                    <MathText text={step.title} />
                  </h3>
                </div>
                <MathText text={step.content_md} className="step-body" />
              </li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}
