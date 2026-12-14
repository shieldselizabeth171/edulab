"use client";

import katex from "katex";
import React, { useMemo } from "react";

interface MathTextProps {
  text: string;
  className?: string;
}

type Segment =
  | { kind: "text"; value: string }
  | { kind: "inline"; value: string }
  | { kind: "display"; value: string };

function tokenizeMath(raw: string): Segment[] {
  const segments: Segment[] = [];
  const regex = /\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = regex.exec(raw)) !== null) {
    if (match.index > lastIndex) {
      segments.push({ kind: "text", value: raw.slice(lastIndex, match.index) });
    }
    if (match[1] !== undefined) {
      segments.push({ kind: "display", value: match[1].trim() });
    } else if (match[2] !== undefined) {
      segments.push({ kind: "inline", value: match[2].trim() });
    }
    lastIndex = regex.lastIndex;
  }

  if (lastIndex < raw.length) {
    segments.push({ kind: "text", value: raw.slice(lastIndex) });
  }
  return segments;
}

function renderKatexHtml(latex: string, displayMode: boolean): string {
  return katex.renderToString(latex, {
    displayMode,
    throwOnError: false,
    strict: false,
  });
}

export function MathText({ text, className }: MathTextProps) {
  const blocks = useMemo(() => {
    // 将后端的 <p>...</p> 与 $$...$$ 拆分为语义段落和独立公式块
    const normalized = text
      .replace(/<p>/gi, "\n\n")
      .replace(/<\/p>/gi, "\n\n")
      .trim();

    // 先按块级 $$...$$ 切分，再切分段落
    const topParts = normalized.split(/(\$\$[\s\S]+?\$\$)/g);
    const out: Array<{ type: "p" | "display"; content: string }> = [];

    for (const part of topParts) {
      const trimmed = part.trim();
      if (!trimmed) continue;
      if (trimmed.startsWith("$$") && trimmed.endsWith("$$")) {
        out.push({ type: "display", content: trimmed.slice(2, -2).trim() });
      } else {
        const paras = trimmed.split(/\n{2,}/);
        for (const p of paras) {
          const pt = p.trim();
          if (pt) out.push({ type: "p", content: pt });
        }
      }
    }
    return out;
  }, [text]);

  return (
    <div className={className}>
      {blocks.map((block, bIdx) => {
        if (block.type === "display") {
          return (
            <div
              key={bIdx}
              className="math-display"
              dangerouslySetInnerHTML={{
                __html: renderKatexHtml(block.content, true),
              }}
            />
          );
        }

        const segments = tokenizeMath(block.content);
        return (
          <p key={bIdx} className="math-paragraph">
            {segments.map((seg, sIdx) => {
              if (seg.kind === "text") {
                return <React.Fragment key={sIdx}>{seg.value}</React.Fragment>;
              }
              if (seg.kind === "inline") {
                return (
                  <span
                    key={sIdx}
                    className="math-inline"
                    dangerouslySetInnerHTML={{
                      __html: renderKatexHtml(seg.value, false),
                    }}
                  />
                );
              }
              return (
                <span
                  key={sIdx}
                  className="math-display-inline"
                  dangerouslySetInnerHTML={{
                    __html: renderKatexHtml(seg.value, true),
                  }}
                />
              );
            })}
          </p>
        );
      })}
    </div>
  );
}
