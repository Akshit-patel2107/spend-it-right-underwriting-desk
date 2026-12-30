import { ChallengeResponse, GoalParseResponse, UnderwritingMemo } from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

export function formatInr(amount: number): string {
  const n = Math.round(amount);
  const sign = n < 0 ? "-" : "";
  const s = Math.abs(n).toString();
  if (s.length <= 3) return `${sign}₹${s}`;
  const last3 = s.slice(-3);
  let rest = s.slice(0, -3);
  const groups: string[] = [];
  while (rest.length > 2) {
    groups.unshift(rest.slice(-2));
    rest = rest.slice(0, -2);
  }
  if (rest) groups.unshift(rest);
  return `${sign}₹${groups.join(",")},${last3}`;
}

export function formatCompact(v: number): string {
  if (Math.abs(v) >= 1_000_000) return `${(v / 1_000_000).toFixed(2)}M`;
  if (Math.abs(v) >= 1_000) return `${(v / 1_000).toFixed(1)}K`;
  return `${Math.round(v)}`;
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`API ${path} failed (${res.status}): ${errText}`);
  }
  return res.json() as Promise<T>;
}

export async function parseGoal(goalText: string): Promise<GoalParseResponse> {
  return postJson<GoalParseResponse>("/api/parse-goal", { goal_text: goalText });
}

export async function createUnderwritingMemo(payload: {
  goal_text: string;
  topics: string[];
  budget_inr: number;
  allow_medical_claims: boolean;
  avoid_list: string[];
  exclude_verify?: boolean;
  version?: string;
}): Promise<UnderwritingMemo> {
  return postJson<UnderwritingMemo>("/api/underwrite", payload);
}

export async function challengeMemo(
  memo: UnderwritingMemo,
  query: string
): Promise<ChallengeResponse> {
  return postJson<ChallengeResponse>("/api/challenge", { memo, query });
}

export async function approveMemo(memo: UnderwritingMemo): Promise<UnderwritingMemo> {
  return postJson<UnderwritingMemo>("/api/approve", { memo });
}

export async function fetchEvalBundle(): Promise<any> {
  const res = await fetch(`${API_BASE}/api/eval`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Eval endpoint failed (${res.status})`);
  return res.json();
}

export async function fetchCreatorsPool(topics: string[]): Promise<any[]> {
  const q = encodeURIComponent(topics.join(","));
  const res = await fetch(`${API_BASE}/api/creators?topics=${q}`, { cache: "no-store" });
  if (!res.ok) return [];
  const data = await res.json();
  return data.creators || [];
}
