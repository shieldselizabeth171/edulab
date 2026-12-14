import type { Metadata } from "next";
import "katex/dist/katex.min.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "立体几何出题与配图台 | edulab",
  description:
    "基于 edulab SymPy 确定性计算内核的随机立体几何计算题生成与高中试卷风黑白虚实线矢量配图工具，支持视角微调与高清 PNG/SVG 导出。",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
