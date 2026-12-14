import type { MetaPayload, ProblemPayload } from "./types";

export async function fetchMeta(): Promise<MetaPayload> {
  const res = await fetch("/api/meta", { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`获取元数据失败（HTTP ${res.status}）`);
  }
  return res.json();
}

export async function fetchRandomProblem(params: {
  solid: string;
  qtype: string;
  seed?: number | null;
}): Promise<ProblemPayload> {
  const query = new URLSearchParams();
  query.set("solid", params.solid || "all");
  query.set("qtype", params.qtype || "all");
  if (params.seed != null && Number.isFinite(params.seed)) {
    query.set("seed", String(Math.trunc(params.seed)));
  }

  const res = await fetch(`/api/problem/random?${query.toString()}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `生成题目失败（HTTP ${res.status}）`;
    try {
      const data = await res.json();
      if (data?.detail) detail = String(data.detail);
    } catch {
      // ignore non-json error
    }
    throw new Error(detail);
  }
  return res.json();
}
