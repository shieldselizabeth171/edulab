"use client";

import React from "react";
import type { QTypeOption, SolidOption } from "@/lib/types";

interface FilterBarProps {
  solids: SolidOption[];
  qtypes: QTypeOption[];
  selectedSolid: string;
  selectedQtype: string;
  seedInput: string;
  loading: boolean;
  onSolidChange: (value: string) => void;
  onQtypeChange: (value: string) => void;
  onSeedInputChange: (value: string) => void;
  onGenerateRandom: () => void;
  onApplySeed: () => void;
}

export function FilterBar({
  solids,
  qtypes,
  selectedSolid,
  selectedQtype,
  seedInput,
  loading,
  onSolidChange,
  onQtypeChange,
  onSeedInputChange,
  onGenerateRandom,
  onApplySeed,
}: FilterBarProps) {
  const handleSeedKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      onApplySeed();
    }
  };

  return (
    <section className="filter-bar" aria-label="出题筛选工具栏">
      <div className="filter-group">
        <label className="field" htmlFor="solid-select">
          <span className="field-label">几何体</span>
          <select
            id="solid-select"
            className="select-control"
            value={selectedSolid}
            onChange={(e) => onSolidChange(e.target.value)}
            disabled={loading}
          >
            <option value="all">全部 12 种多面体</option>
            <option value="advanced">全部高考进阶几何体（6 种）</option>
            <option value="basic">全部基础标准几何体（6 种）</option>
            <optgroup label="高考进阶多面体">
              {solids
                .filter((s) => s.group === "advanced")
                .map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
            </optgroup>
            <optgroup label="基础标准多面体">
              {solids
                .filter((s) => s.group !== "advanced")
                .map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
            </optgroup>
          </select>
        </label>

        <label className="field" htmlFor="qtype-select">
          <span className="field-label">考点题型</span>
          <select
            id="qtype-select"
            className="select-control"
            value={selectedQtype}
            onChange={(e) => onQtypeChange(e.target.value)}
            disabled={loading}
          >
            <option value="all">全部计算题型</option>
            {qtypes.map((q) => (
              <option key={q.id} value={q.id}>
                {q.label}
              </option>
            ))}
          </select>
        </label>

        <div className="field field-seed">
          <label className="field-label" htmlFor="seed-input">
            题目种子
          </label>
          <div className="seed-input-wrap">
            <input
              id="seed-input"
              className="text-control"
              type="text"
              inputMode="numeric"
              value={seedInput}
              onChange={(e) => onSeedInputChange(e.target.value)}
              onKeyDown={handleSeedKeyDown}
              placeholder="输入种子回车复现"
              disabled={loading}
            />
            <button
              id="apply-seed-btn"
              type="button"
              className="btn btn-subtle btn-compact"
              onClick={onApplySeed}
              disabled={loading || !seedInput.trim()}
              title="按当前种子重现题目"
            >
              定位
            </button>
          </div>
        </div>
      </div>

      <div className="filter-actions">
        <button
          id="generate-btn"
          type="button"
          className="btn btn-primary"
          onClick={onGenerateRandom}
          disabled={loading}
        >
          {loading ? "正在算题..." : "随机生成新题"}
          <kbd className="kbd-hint" aria-hidden="true">
            R
          </kbd>
        </button>
      </div>
    </section>
  );
}
