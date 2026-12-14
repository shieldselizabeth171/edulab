export interface SolidOption {
  id: string;
  label: string;
  short: string;
  group?: "basic" | "advanced";
}

export interface QTypeOption {
  id: string;
  label: string;
}

export interface MetaPayload {
  solids: SolidOption[];
  qtypes: QTypeOption[];
  template_count: number;
}

export interface CameraAngle {
  az: number;
  el: number;
}

export interface RightAngleMark {
  v: string;
  a: string;
  b: string;
}

export interface FigureSpec {
  points: Record<string, [number, number, number]>;
  faces: string[][];
  given_segments: [string, string][];
  dots: string[];
  right_angles: RightAngleMark[];
  default_camera: CameraAngle;
}

export interface SolutionStep {
  title: string;
  content_md: string;
}

export interface ProblemPayload {
  seed: number;
  solid: string;
  solid_label: string;
  qtype: string;
  qtype_label: string;
  template_id: string;
  params: Record<string, unknown>;
  problem_latex: string;
  problem_plain: string;
  answer_label: string;
  answer_latex: string;
  answer_plain: string;
  steps: SolutionStep[];
  solution_markdown: string;
  figure: FigureSpec;
}

export type LineWeightPreset = "thin" | "standard" | "bold";

export interface RenderOptions {
  weight: LineWeightPreset;
  transparentBg: boolean;
  showDots: boolean;
  showRightAngles: boolean;
}
