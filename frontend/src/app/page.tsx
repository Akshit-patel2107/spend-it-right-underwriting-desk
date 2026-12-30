"use client";

import React, { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Download,
  Eye,
  FileText,
  GitCompareArrows,
  Lock,
  Plus,
  RotateCcw,
  Scissors,
  ShieldCheck,
  Sparkles,
  Stamp,
  X,
} from "lucide-react";
import {
  API_BASE,
  approveMemo,
  challengeMemo,
  createUnderwritingMemo,
  fetchCreatorsPool,
  formatCompact,
  formatInr,
  parseGoal,
} from "@/lib/api";
import {
  ChallengeResponse,
  GoalParseResponse,
  ProvenanceReceipt,
  UnderwritingMemo,
} from "@/lib/types";
import { AllocationCard } from "@/components/AllocationCard";
import { JudgeModeDrawer } from "@/components/JudgeModeDrawer";
import { DataOriginBadge, NumberWithReceipt } from "@/components/NumberWithReceipt";
import { OrbitalVisualizer } from "@/components/OrbitalVisualizer";
import { StampBadge } from "@/components/StampBadge";
import { SPRING_TACTILE } from "@/lib/motion";

type DeskStage = "briefing" | "charter" | "memo" | "challenge" | "approval";

const EXAMPLE_GOALS = [
  "We are launching a sunscreen for college students and we have ₹10,00,000.",
  "Launch an affordable AI study app for engineering freshers with ₹7,50,000.",
  "Promote a sweat-proof outdoor hydration drink across campus athletes for ₹6,00,000.",
];

export default function UnderwritingDeskPage() {
  const [stage, setStage] = useState<DeskStage>("briefing");
  const [goalInput, setGoalInput] = useState(EXAMPLE_GOALS[0]);
  const [charter, setCharter] = useState<GoalParseResponse | null>(null);
  const [allowMedical, setAllowMedical] = useState(false);
  const [excludeVerify, setExcludeVerify] = useState(false);
  const [newTopic, setNewTopic] = useState("");
  const [memo, setMemo] = useState<UnderwritingMemo | null>(null);
  const [creatorsPool, setCreatorsPool] = useState<any[]>([]);
  const [challengeInput, setChallengeInput] = useState("");
  const [challengeResult, setChallengeResult] = useState<ChallengeResponse | null>(null);
  const [highlightedId, setHighlightedId] = useState<string | null>(null);

  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [judgeOpen, setJudgeOpen] = useState(false);
  const [highlightLabels, setHighlightLabels] = useState(false);
  const [activeReceipt, setActiveReceipt] = useState<ProvenanceReceipt | null>(null);
  const [stampImpact, setStampImpact] = useState(false);

  // Sync live entities while typing in Briefing Desk
  const quickBudgetMatch = goalInput.match(/(?:₹|rs\.?\s*)?([\d,]+(?:\.\d+)?)\s*(?:lakh|lac|k)?/i);

  async function handleParseGoal(customText?: string) {
    const txt = (customText ?? goalInput).trim();
    if (!txt) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const parsed = await parseGoal(txt);
      setCharter(parsed);
      setAllowMedical(parsed.allow_medical_claims);
      setStage("charter");
    } catch (e: any) {
      setErrorMsg(e?.message || "Failed to connect to underwriting backend.");
    } finally {
      setBusy(false);
    }
  }

  async function handleBuildMemo() {
    if (!charter) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const [m, pool] = await Promise.all([
        createUnderwritingMemo({
          goal_text: charter.goal_text,
          topics: charter.topics,
          budget_inr: charter.budget_inr,
          allow_medical_claims: allowMedical,
          avoid_list: charter.avoid_list,
          exclude_verify: excludeVerify,
          version: "v1.0",
        }),
        fetchCreatorsPool(charter.topics),
      ]);
      setMemo(m);
      setCreatorsPool(pool);
      setChallengeResult(null);
      setStage("memo");
    } catch (e: any) {
      setErrorMsg(e?.message || "Failed to underwrite campaign.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRunChallenge(qText?: string) {
    if (!memo) return;
    const q = (qText ?? challengeInput).trim();
    if (!q) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await challengeMemo(memo, q);
      setChallengeResult(res);
      if (res.target_creator?.creator_id) {
        setHighlightedId(res.target_creator.creator_id);
      }
      setStage("challenge");
    } catch (e: any) {
      setErrorMsg(e?.message || "Challenge failed.");
    } finally {
      setBusy(false);
    }
  }

  function handleApplyRevision() {
    if (!challengeResult) return;
    if (challengeResult.revised_memo) {
      setMemo(challengeResult.revised_memo);
    } else if (challengeResult.what_if_memo) {
      setMemo(challengeResult.what_if_memo);
    }
    setChallengeResult(null);
    setHighlightedId(null);
    setStage("memo");
  }

  async function handleApprovePlan() {
    if (!memo) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const locked = await approveMemo(memo);
      setMemo(locked);
      setStampImpact(true);
      setTimeout(() => setStampImpact(false), 650);
    } catch (e: any) {
      setErrorMsg(e?.message || "Approval failed.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    // Allow direct keyboard Escape to close Judge Drawer
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setJudgeOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const isDarkCanvas = stage === "briefing";
  const isApproved = memo?.status === "UNDERWRITTEN_PILOT_LOCKED";

  return (
    <div
      className={`min-h-screen transition-colors duration-500 ${
        isDarkCanvas ? "obsidian-horizon text-gallery" : "gallery-desk text-ink"
      }`}
    >
      {/* Persistent Top Desk Header */}
      <header
        className={`sticky top-0 z-40 border-b backdrop-blur-md transition-colors ${
          isDarkCanvas
            ? "border-white/10 bg-obsidian/75 text-gallery"
            : "border-ink/10 bg-gallery/85 text-ink"
        }`}
      >
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setStage("briefing")}
              className="flex items-center gap-2.5 text-left"
            >
              <span className="flex h-7 w-7 items-center justify-center rounded border border-cobalt/50 bg-cobalt/15 font-mono text-xs font-bold tracking-tight text-cobalt">
                [SR]
              </span>
              <div>
                <div className="font-mono text-[10px] uppercase tracking-[0.18em] opacity-60">
                  Live2.ai · EnCode 2027
                </div>
                <div className="text-sm font-semibold tracking-tight">
                  Spend It Right <span className="font-normal opacity-60">— Underwriting Desk</span>
                </div>
              </div>
            </button>

            {memo && (
              <div className="hidden items-center gap-2 border-l border-current/15 pl-3 font-mono text-[11px] md:flex">
                <span className="opacity-55">FILE</span>
                <span className="font-bold">{memo.file_no}</span>
                <span className="rounded bg-cobalt/15 px-1.5 py-0.5 text-[10px] text-cobalt">
                  {memo.version}
                </span>
              </div>
            )}
          </div>

          {/* Breadcrumb Steps */}
          <nav className="hidden items-center gap-1 font-mono text-[10px] uppercase tracking-wider lg:flex">
            {(
              [
                ["briefing", "1. Briefing"],
                ["charter", "2. Charter"],
                ["memo", "3. Underwriting Memo"],
                ["challenge", "4. Challenge"],
                ["approval", "5. Approval"],
              ] as [DeskStage, string][]
            ).map(([key, label]) => {
              const disabled =
                (key === "charter" && !charter) ||
                ((key === "memo" || key === "challenge" || key === "approval") && !memo);
              const active = stage === key;
              return (
                <button
                  key={key}
                  type="button"
                  disabled={disabled}
                  onClick={() => setStage(key)}
                  className={`rounded-full px-2.5 py-1 transition ${
                    active
                      ? isDarkCanvas
                        ? "bg-white text-ink font-semibold"
                        : "bg-ink text-gallery font-semibold"
                      : disabled
                      ? "opacity-30 cursor-not-allowed"
                      : "opacity-65 hover:opacity-100"
                  }`}
                >
                  {label}
                </button>
              );
            })}
          </nav>

          {/* Right Controls: REAL/SIM Toggle + Judge Mode */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setHighlightLabels((v) => !v)}
              className={`rounded-full border px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider transition ${
                highlightLabels
                  ? "border-verify bg-verify/20 text-verify font-semibold"
                  : isDarkCanvas
                  ? "border-white/20 text-white/75 hover:border-white/40"
                  : "border-ink/20 text-ink/75 hover:border-ink/40"
              }`}
            >
              {highlightLabels ? "REAL/SIM: ON" : "REAL/SIM"}
            </button>

            <button
              type="button"
              onClick={() => setJudgeOpen(true)}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-[10px] uppercase tracking-wider transition ${
                isDarkCanvas
                  ? "border-cobaltglow/50 bg-cobalt/15 text-cobaltglow hover:bg-cobalt/25"
                  : "border-cobalt/40 bg-cobalt/10 text-cobalt hover:bg-cobalt/20"
              }`}
            >
              <Eye className="h-3 w-3" /> Judge Mode
            </button>
          </div>
        </div>
      </header>

      {errorMsg && (
        <div className="mx-auto mt-3 max-w-4xl px-4">
          <div className="flex items-center justify-between rounded-lg border border-vermilion/50 bg-vermilion/15 px-4 py-2.5 text-sm text-vermilion">
            <span>{errorMsg}</span>
            <button type="button" onClick={() => setErrorMsg(null)}>
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      {/* =====================================================================
          SCREEN 1 — THE BRIEFING DESK (Obsidian Editorial Luxury)
          ===================================================================== */}
      {stage === "briefing" && (
        <main className="relative mx-auto max-w-5xl px-4 pb-20 pt-10 sm:px-6 sm:pt-16">
          {/* Fine monochrome orbital registration overlay */}
          <svg
            aria-hidden
            viewBox="0 0 800 320"
            className="pointer-events-none absolute left-1/2 top-4 -z-0 w-full max-w-4xl -translate-x-1/2 opacity-25"
          >
            <circle cx="400" cy="180" r="240" fill="none" stroke="rgba(255,255,255,0.25)" strokeWidth="0.7" />
            <circle cx="400" cy="180" r="170" fill="none" stroke="rgba(79,140,255,0.45)" strokeWidth="0.7" strokeDasharray="3 5" />
            <line x1="120" y1="180" x2="680" y2="180" stroke="rgba(255,255,255,0.14)" strokeWidth="0.6" />
          </svg>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="relative z-10 text-center"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-white/75">
              <span className="h-1.5 w-1.5 rounded-full bg-cobaltglow" />
              Campaign Underwriting Desk · Staged Capital
            </div>
            <h1 className="mt-5 font-serif text-4xl leading-[1.06] tracking-tight text-white sm:text-6xl">
              &ldquo;Every rupee is a <span className="italic text-white/85">hypothesis.</span>&rdquo;
            </h1>
            <p className="mx-auto mt-3 max-w-2xl text-sm text-white/65 sm:text-base">
              Don&rsquo;t buy creators. Underwrite the campaign before you fund it — with P10/P50/P90
              quantile forecasts, Pilot/Scale tranches, and explicit falsifiers.
            </p>
          </motion.div>

          {/* Floating Obsidian Briefing Slate + Pinned Manila Vellum Marginalia */}
          <div className="relative z-10 mt-10 grid items-start gap-5 lg:grid-cols-12">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ type: "spring", stiffness: 140, damping: 22, delay: 0.12 }}
              className="obsidian-slate rounded-2xl p-5 sm:p-7 lg:col-span-8"
            >
              <div className="flex items-center justify-between border-b border-white/10 pb-3">
                <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-white/55">
                  Briefing Input · Plain Language
                </span>
                <span className="font-mono text-[10px] text-cobaltglow">
                  40% Pilot · 45% Scale · 15% Reserve
                </span>
              </div>

              <label htmlFor="goal-box" className="sr-only">
                Campaign goal and budget
              </label>
              <textarea
                id="goal-box"
                rows={3}
                value={goalInput}
                onChange={(e) => setGoalInput(e.target.value)}
                placeholder="We are launching a sunscreen for college students and we have ₹10,00,000."
                className="mt-4 w-full resize-none rounded-xl border border-white/15 bg-black/40 p-4 text-base text-white placeholder-white/35 focus:border-cobaltglow focus:outline-none sm:text-lg"
              />

              {/* Live Extracted Entity Chips */}
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span className="font-mono text-[10px] uppercase tracking-wider text-white/45">
                  Detected:
                </span>
                {goalInput.toLowerCase().includes("sunscreen") && (
                  <span className="rounded-full border border-white/15 bg-white/10 px-2.5 py-0.5 font-mono text-[11px] text-white">
                    Category: Sunscreen
                  </span>
                )}
                {goalInput.toLowerCase().includes("college") && (
                  <span className="rounded-full border border-white/15 bg-white/10 px-2.5 py-0.5 font-mono text-[11px] text-white">
                    Audience: College
                  </span>
                )}
                {quickBudgetMatch && (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-cobaltglow/40 bg-cobalt/20 px-2.5 py-0.5 font-mono text-[11px] text-cobaltglow">
                    Budget: {quickBudgetMatch[0]} <DataOriginBadge label="SIM" />
                  </span>
                )}
              </div>

              {/* Example chips */}
              <div className="mt-4 flex flex-wrap gap-2">
                {EXAMPLE_GOALS.map((ex, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setGoalInput(ex)}
                    className="rounded-lg border border-white/10 bg-white/[0.04] px-2.5 py-1.5 text-left text-xs text-white/65 transition hover:border-white/25 hover:text-white"
                  >
                    {ex.slice(0, 56)}…
                  </button>
                ))}
              </div>

              <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-white/10 pt-5">
                <button
                  type="button"
                  onClick={() => {
                    setGoalInput(EXAMPLE_GOALS[0]);
                    handleParseGoal(EXAMPLE_GOALS[0]);
                  }}
                  disabled={busy}
                  className="rounded-full border border-white/20 px-4 py-2 font-mono text-[11px] uppercase tracking-wider text-white/80 transition hover:border-white/45 hover:text-white"
                >
                  Load ₹10,00,000 Example Case File
                </button>

                <button
                  type="button"
                  onClick={() => handleParseGoal()}
                  disabled={busy || !goalInput.trim()}
                  className="inline-flex items-center gap-2 rounded-full bg-cobalt px-6 py-2.5 text-sm font-medium text-white shadow-[0_0_28px_-4px_rgba(47,111,237,0.75)] transition hover:bg-cobaltglow disabled:opacity-50"
                >
                  {busy ? "Parsing Charter…" : "Open Underwriting Dossier"}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </motion.div>

            {/* Pinned Manila Vellum Marginalia: One-Question Rule Preview */}
            <motion.aside
              initial={{ opacity: 0, rotate: 2, y: 20 }}
              animate={{ opacity: 1, rotate: -1.4, y: 0 }}
              transition={{ type: "spring", stiffness: 120, damping: 20, delay: 0.25 }}
              className="vellum-note relative rounded-lg p-5 text-ink lg:col-span-4"
            >
              <div className="archival-tape mx-auto -mt-7 mb-3 h-4 w-20 rounded-sm" />
              <div className="font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-vermilion">
                One-Question Rule · Desk Protocol
              </div>
              <p className="mt-2 font-serif text-lg leading-snug text-ink">
                We never interrogate managers with 20-field forms.
              </p>
              <p className="mt-2 text-xs leading-relaxed text-ink/75">
                The desk asks a single question <strong>only if</strong> the answer changes creator
                eligibility or tranche allocation (e.g., whether clinical SPF claims are allowed).
                Everything else is inferred as editable Charter chips.
              </p>
              <div className="mt-4 border-t border-ink/15 pt-2.5 font-mono text-[10px] text-ink/60">
                ✓ Zero unverified LLM numbers
                <br />✓ Creator identities anonymized (C-001…)
                <br />✓ Temporal quantile GBDT + Isolation Forest
              </div>
            </motion.aside>
          </div>
        </main>
      )}

      {/* =====================================================================
          SCREEN 2 — CAMPAIGN CHARTER (Tactile Case-File Folder Tabs)
          ===================================================================== */}
      {stage === "charter" && charter && (
        <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ type: "spring", stiffness: 140, damping: 22 }}
            className="archival-sheet relative rounded-2xl border border-ink/15 p-6 text-ink sm:p-8"
          >
            {/* Folder Tab Header */}
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-ink/15 pb-5">
              <div>
                <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ink/55">
                  Screen 2 · Campaign Charter & Assumptions
                </div>
                <h2 className="mt-1 font-serif text-3xl text-ink">
                  Confirm Scope Before Underwriting
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setStage("briefing")}
                className="font-mono text-xs uppercase tracking-wider text-ink/60 hover:text-ink"
              >
                ← Edit Goal Text
              </button>
            </div>

            <div className="mt-6 grid gap-6 lg:grid-cols-12">
              <div className="space-y-5 lg:col-span-8">
                {/* Budget & Tranche Preview */}
                <div className="rounded-xl border border-ink/15 bg-white/65 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[10px] uppercase tracking-wider text-ink/60">
                      Campaign Budget <DataOriginBadge label="SIM" prominent />
                    </span>
                    <div className="flex items-center gap-2">
                      {[600_000, 1_000_000, 1_500_000].map((amt) => (
                        <button
                          key={amt}
                          type="button"
                          onClick={() => setCharter({ ...charter, budget_inr: amt })}
                          className={`rounded px-2 py-0.5 font-mono text-[10px] transition ${
                            charter.budget_inr === amt
                              ? "bg-ink text-gallery"
                              : "border border-ink/15 bg-gallery text-ink/70 hover:border-ink/40"
                          }`}
                        >
                          {formatInr(amt)}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="mt-2 flex items-baseline gap-3">
                    <input
                      type="number"
                      step={50000}
                      min={100000}
                      value={charter.budget_inr}
                      onChange={(e) =>
                        setCharter({
                          ...charter,
                          budget_inr: Math.max(100_000, Number(e.target.value) || 100_000),
                        })
                      }
                      className="w-48 rounded-lg border border-ink/20 bg-white px-3 py-1.5 font-mono text-xl font-bold text-ink tabular-nums focus:border-cobalt focus:outline-none"
                    />
                    <span className="font-mono text-sm text-ink/60">
                      ({formatInr(charter.budget_inr)})
                    </span>
                  </div>

                  {/* 3-Segment Tranche Bar Preview */}
                  <div className="mt-4">
                    <div className="flex h-3 overflow-hidden rounded-full border border-ink/15">
                      <div className="bg-cobalt" style={{ width: "40%" }} />
                      <div className="bg-ink/80" style={{ width: "45%" }} />
                      <div className="bg-manila" style={{ width: "15%" }} />
                    </div>
                    <div className="mt-1.5 flex flex-wrap justify-between gap-2 font-mono text-[10px] text-ink/70">
                      <span>Pilot 40%: {formatInr(charter.budget_inr * 0.4)} (now)</span>
                      <span>Scale 45%: {formatInr(charter.budget_inr * 0.45)} (checkpoint)</span>
                      <span>Reserve 15%: {formatInr(charter.budget_inr * 0.15)} (held)</span>
                    </div>
                  </div>
                </div>

                {/* Editable Topic Chips */}
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ink/60">
                    Target Topics (Click × to remove or add)
                  </div>
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    {charter.topics.map((t) => (
                      <span
                        key={t}
                        className="inline-flex items-center gap-1.5 rounded-full border border-ink/20 bg-white px-3 py-1 font-mono text-xs text-ink"
                      >
                        #{t}
                        <button
                          type="button"
                          onClick={() =>
                            setCharter({
                              ...charter,
                              topics: charter.topics.filter((x) => x !== t),
                            })
                          }
                          className="text-ink/45 hover:text-vermilion"
                        >
                          <X className="h-3 w-3" />
                        </button>
                      </span>
                    ))}
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        const clean = newTopic.trim().toLowerCase();
                        if (clean && !charter.topics.includes(clean)) {
                          setCharter({ ...charter, topics: [...charter.topics, clean] });
                        }
                        setNewTopic("");
                      }}
                      className="inline-flex items-center gap-1"
                    >
                      <input
                        value={newTopic}
                        onChange={(e) => setNewTopic(e.target.value)}
                        placeholder="+ topic"
                        className="w-24 rounded-full border border-dashed border-ink/25 bg-transparent px-2.5 py-1 font-mono text-xs focus:border-cobalt focus:outline-none"
                      />
                      <button type="submit" className="rounded-full p-1 text-ink/60 hover:text-cobalt">
                        <Plus className="h-3.5 w-3.5" />
                      </button>
                    </form>
                  </div>
                </div>

                {/* Archetypes & Avoid List */}
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-xl border border-ink/10 bg-white/55 p-3.5">
                    <div className="font-mono text-[10px] uppercase tracking-wider text-ink/55">
                      Inferred Archetypes
                    </div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {charter.archetypes.map((a) => (
                        <span
                          key={a}
                          className="rounded border border-ink/15 bg-gallery px-2 py-0.5 text-xs text-ink/85"
                        >
                          {a}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-xl border border-ink/10 bg-white/55 p-3.5">
                    <div className="font-mono text-[10px] uppercase tracking-wider text-ink/55">
                      Avoid & Guardrails
                    </div>
                    <div className="mt-2 space-y-1.5">
                      {charter.avoid_list.map((av) => (
                        <div key={av} className="text-xs text-ink/80">
                          • {av}
                        </div>
                      ))}
                      <label className="mt-2 flex items-center gap-2 text-xs text-ink/85">
                        <input
                          type="checkbox"
                          checked={excludeVerify}
                          onChange={(e) => setExcludeVerify(e.target.checked)}
                          className="rounded border-ink/30"
                        />
                        Exclude all VERIFY creators (TRUSTED only)
                      </label>
                    </div>
                  </div>
                </div>

                {/* Assumptions */}
                <div className="rounded-xl border border-ink/10 bg-manila/45 p-3.5">
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ink/60">
                    Declared Assumptions
                  </div>
                  <div className="mt-2 grid gap-2 sm:grid-cols-2">
                    {charter.assumptions.map((a) => (
                      <div key={a.key} className="flex items-start justify-between gap-2 text-xs">
                        <div>
                          <span className="font-semibold">{a.key}:</span> {a.value}
                        </div>
                        <DataOriginBadge label={a.label} prominent />
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Right Column: One-Question Rule Vellum Note */}
              <div className="lg:col-span-4">
                {charter.one_question ? (
                  <div className="vellum-note rounded-xl p-5">
                    <div className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-vermilion">
                      One-Question Gate
                    </div>
                    <p className="mt-2 text-sm font-semibold text-ink">
                      {charter.one_question.question}
                    </p>
                    <p className="mt-1.5 text-xs text-ink/70">
                      {charter.one_question.why_it_matters}
                    </p>
                    <div className="mt-3 space-y-2">
                      {charter.one_question.options.map((opt) => (
                        <button
                          key={String(opt.value)}
                          type="button"
                          onClick={() => setAllowMedical(opt.value)}
                          className={`w-full rounded-lg border px-3 py-2 text-left text-xs transition ${
                            allowMedical === opt.value
                              ? "border-cobalt bg-cobalt/10 font-semibold text-ink"
                              : "border-ink/15 bg-white/60 text-ink/75 hover:bg-white"
                          }`}
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="vellum-note rounded-xl p-5">
                    <div className="font-mono text-[10px] uppercase tracking-wider text-trusted">
                      No Blocking Questions
                    </div>
                    <p className="mt-2 text-xs text-ink/75">
                      Charter assumptions are unambiguous. Ready to compute quantile forecasts and
                      tranche optimization.
                    </p>
                  </div>
                )}

                <button
                  type="button"
                  onClick={handleBuildMemo}
                  disabled={busy}
                  className="mt-6 flex w-full items-center justify-center gap-2 rounded-full bg-ink px-5 py-3 text-sm font-semibold text-gallery shadow-lg transition hover:bg-cobalt disabled:opacity-50"
                >
                  {busy ? "Running 3 ML Agents…" : "Looks right → Build Plan"}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          </motion.div>
        </main>
      )}

      {/* =====================================================================
          SCREEN 3 — THE UNDERWRITING MEMO (Hero Split-Stage Dossier)
          ===================================================================== */}
      {stage === "memo" && memo && (
        <main className="mx-auto max-w-7xl px-4 pb-28 pt-7 sm:px-6">
          <div className="grid items-start gap-6 lg:grid-cols-12">
            {/* LEFT / CENTER (70%): 600gsm Archival Dossier Sheet */}
            <motion.section
              initial={{ opacity: 0, rotateX: 8, y: 24 }}
              animate={{ opacity: 1, rotateX: 0, y: 0 }}
              transition={SPRING_TACTILE}
              className="archival-sheet relative rounded-2xl border border-ink/15 p-5 text-ink sm:p-8 lg:col-span-8"
            >
              {/* Brushed steel paperclip visual accent */}
              <div
                aria-hidden
                className="absolute -top-3 right-10 h-10 w-4 rounded-full border-2 border-zinc-400 bg-gradient-to-b from-zinc-200 to-zinc-400 opacity-85 shadow"
              />

              {/* Dossier Header: File No, Barcode, Rubber Stamp */}
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/15 pb-5">
                <div>
                  <div className="flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-[0.16em] text-ink/55">
                    <span>FILE NO. {memo.file_no}</span>
                    <span>·</span>
                    <span>{memo.memo_id}</span>
                    <span>·</span>
                    <span>{memo.version}</span>
                  </div>
                  <h1 className="mt-1.5 font-serif text-3xl leading-tight text-ink sm:text-4xl">
                    Campaign Underwriting Memo
                  </h1>
                  <p className="mt-1 max-w-xl text-xs text-ink/70">{memo.charter.goal_text}</p>
                </div>

                <div className="flex flex-col items-end gap-2">
                  <div className="flex flex-wrap justify-end gap-1.5">
                    <StampBadge variant="classified" />
                    <StampBadge variant={isApproved ? "pilot-locked" : "staged-ready"} />
                  </div>
                  {/* Dynamic Barcode */}
                  <div className="flex items-center gap-2">
                    <div className="flex h-4 items-end gap-[1.5px] opacity-75" aria-hidden>
                      {Array.from({ length: 26 }).map((_, i) => (
                        <span
                          key={i}
                          className="bg-ink"
                          style={{
                            width: i % 4 === 0 ? "2px" : "1px",
                            height: `${8 + ((i * 5 + memo.file_no.charCodeAt(0)) % 8)}px`,
                          }}
                        />
                      ))}
                    </div>
                    <span className="font-mono text-[9px] text-ink/50">{memo.file_no}</span>
                  </div>
                </div>
              </div>

              {/* Hero KPI Band: P50 Expected Reach + Budget Tranche Bar */}
              <div className="mt-5 grid gap-5 rounded-xl border border-ink/10 bg-white/65 p-4 sm:grid-cols-12">
                <div className="sm:col-span-5">
                  <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-ink/55">
                    P50 Expected Reach (80% CI)
                  </div>
                  <div className="mt-1 font-impact text-3xl tracking-tight text-ink sm:text-4xl">
                    <NumberWithReceipt
                      display={formatCompact(memo.summary.expected_p50_views)}
                      receipt={memo.receipts.total_p50}
                      highlightLabels={highlightLabels}
                      onInspect={setActiveReceipt}
                    />
                  </div>
                  <div className="mt-1 font-mono text-xs text-ink/70">
                    Interval:{" "}
                    <NumberWithReceipt
                      display={formatCompact(memo.summary.expected_p10_views)}
                      receipt={memo.receipts.total_p10}
                      highlightLabels={highlightLabels}
                      onInspect={setActiveReceipt}
                    />{" "}
                    –{" "}
                    <NumberWithReceipt
                      display={formatCompact(memo.summary.expected_p90_views)}
                      receipt={memo.receipts.total_p90}
                      highlightLabels={highlightLabels}
                      onInspect={setActiveReceipt}
                    />{" "}
                    · Confidence: <strong>{memo.summary.overall_confidence}</strong>
                  </div>
                </div>

                <div className="sm:col-span-7">
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-ink/60">
                    <span>
                      Staged Capital:{" "}
                      <NumberWithReceipt
                        display={formatInr(memo.summary.total_budget_inr)}
                        receipt={memo.receipts.total_budget}
                        highlightLabels={highlightLabels}
                        onInspect={setActiveReceipt}
                      />
                    </span>
                    <DataOriginBadge label="SIM" prominent={highlightLabels} />
                  </div>
                  <div className="mt-2 flex h-4 overflow-hidden rounded-full border border-ink/15">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${memo.summary.pilot_pct}%` }}
                      transition={{ duration: 0.6 }}
                      className="bg-cobalt"
                    />
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${memo.summary.scale_pct}%` }}
                      transition={{ duration: 0.6, delay: 0.1 }}
                      className="bg-ink"
                    />
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${memo.summary.reserve_pct}%` }}
                      transition={{ duration: 0.6, delay: 0.2 }}
                      className="bg-manila"
                    />
                  </div>
                  <div className="mt-2 grid grid-cols-3 gap-2 font-mono text-[10px]">
                    <div>
                      <span className="inline-block h-2 w-2 rounded-full bg-cobalt mr-1" />
                      Pilot:{" "}
                      <NumberWithReceipt
                        display={formatInr(memo.summary.pilot_inr)}
                        receipt={memo.receipts.pilot_tranche}
                        highlightLabels={highlightLabels}
                        onInspect={setActiveReceipt}
                      />
                    </div>
                    <div>
                      <span className="inline-block h-2 w-2 rounded-full bg-ink mr-1" />
                      Scale:{" "}
                      <NumberWithReceipt
                        display={formatInr(memo.summary.scale_inr)}
                        receipt={memo.receipts.scale_tranche}
                        highlightLabels={highlightLabels}
                        onInspect={setActiveReceipt}
                      />
                    </div>
                    <div>
                      <span className="inline-block h-2 w-2 rounded-full bg-manila border border-ink/30 mr-1" />
                      Reserve:{" "}
                      <NumberWithReceipt
                        display={formatInr(memo.summary.reserve_inr)}
                        receipt={memo.receipts.reserve_tranche}
                        highlightLabels={highlightLabels}
                        onInspect={setActiveReceipt}
                      />
                    </div>
                  </div>
                </div>
              </div>

              {/* Guarded Executive Narrative */}
              <div className="mt-4 rounded-lg border border-ink/10 bg-gallery/80 px-4 py-3 text-xs leading-relaxed text-ink/85">
                <span className="mr-2 font-mono text-[9px] uppercase tracking-wider text-cobalt">
                  [NUMBERGATEWAY™ VERIFIED SUMMARY]
                </span>
                {memo.summary.narrative}
              </div>

              {/* Creator Allocation Cards */}
              <div className="mt-6">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-ink/70">
                    Underwritten Creator Bets ({memo.allocations.length})
                  </h2>
                  <span className="font-mono text-[10px] text-ink/55">
                    Click any number for provenance receipt
                  </span>
                </div>
                <div className="space-y-4">
                  {memo.allocations.map((alloc, i) => (
                    <AllocationCard
                      key={alloc.creator_id}
                      alloc={alloc}
                      index={i}
                      highlightLabels={highlightLabels}
                      onChallenge={(cid) => handleRunChallenge(`Why not ${cid}?`)}
                      onInspectReceipt={setActiveReceipt}
                    />
                  ))}
                </div>
              </div>

              {/* Regret Counterfactual Strip */}
              <div className="mt-6 rounded-xl border border-ink/15 bg-white/70 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-ink/70">
                    What We Gave Up · Regret Counterfactual vs Most-Followed Creators
                  </div>
                  <DataOriginBadge label="SIM" prominent={highlightLabels} />
                </div>
                <div className="mt-2.5 grid gap-3 sm:grid-cols-3">
                  <div>
                    <div className="font-mono text-[9px] uppercase text-ink/50">
                      Top-Follower Baseline
                    </div>
                    <div className="font-mono text-base font-bold text-ink">
                      <NumberWithReceipt
                        display={formatCompact(memo.regret_summary.baseline_p50_views)}
                        receipt={memo.receipts.tf_baseline_p50}
                        highlightLabels={highlightLabels}
                        onInspect={setActiveReceipt}
                      />{" "}
                      <span className="text-xs font-normal text-ink/60">raw views</span>
                    </div>
                    <div className="font-mono text-[10px] text-ink/55">
                      Backed{" "}
                      {memo.regret_summary.baseline_picks.map((p) => `${p.creator_id} (${p.posts}x)`).join(", ")}
                    </div>
                  </div>
                  <div>
                    <div className="font-mono text-[9px] uppercase text-ink/50">
                      Underwritten Plan
                    </div>
                    <div className="font-mono text-base font-bold text-cobalt">
                      {formatCompact(memo.regret_summary.underwritten_p50_views)}{" "}
                      <span className="text-xs font-normal text-ink/60">staged views</span>
                    </div>
                    <div className="font-mono text-[10px] text-ink/55">
                      {memo.allocations.length} diversified creators ·{" "}
                      {formatCompact(memo.summary.expected_p50_engagements)} P50 engagements
                    </div>
                  </div>
                  <div>
                    <div className="font-mono text-[9px] uppercase text-ink/50">
                      Raw View Trade-off
                    </div>
                    <div className="font-mono text-base font-bold text-ink">
                      <NumberWithReceipt
                        display={`${memo.regret_summary.net_view_delta >= 0 ? "+" : ""}${formatCompact(
                          memo.regret_summary.net_view_delta
                        )}`}
                        receipt={memo.receipts.tf_delta}
                        highlightLabels={highlightLabels}
                        onInspect={setActiveReceipt}
                      />
                    </div>
                    <div className="text-[11px] text-ink/65">
                      Trades generic celebrity vanity reach for topic match + stop-loss gating.
                    </div>
                  </div>
                </div>
              </div>

              {/* Dissent Ledger */}
              <div className="mt-6 rounded-xl border border-ink/15 bg-obsidian p-4 text-gallery">
                <div className="flex items-center justify-between border-b border-white/10 pb-2.5">
                  <div>
                    <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-cobaltglow">
                      Dissent Ledger · Multi-Agent Conflict Resolution
                    </div>
                    <div className="text-xs text-white/65">
                      Trend Scout · Influencer Intel · Campaign Auditor disagreements settled into rules
                    </div>
                  </div>
                </div>
                <div className="mt-3 divide-y divide-white/10">
                  {memo.dissent_ledger.map((d) => (
                    <div key={d.creator_id} className="py-2.5 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-white">{d.creator_id}</span>
                          <span className="text-white/70">{d.conflict}</span>
                        </div>
                        <span className="rounded border border-vermilion/50 bg-vermilion/15 px-2 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider text-vermilion">
                          {d.resolution_rule}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-white/60">{d.explanation}</p>
                    </div>
                  ))}
                </div>
              </div>
            </motion.section>

            {/* RIGHT RAIL (30%): Orbital Visualizer & Quick Challenge Controls */}
            <aside className="space-y-5 lg:col-span-4 lg:sticky lg:top-20">
              <OrbitalVisualizer
                allocations={memo.allocations}
                allCandidates={creatorsPool}
                highlightedId={highlightedId}
                onSelectCreator={(cid) => handleRunChallenge(`Why not ${cid}?`)}
              />

              {/* Quick Challenge Console */}
              <div className="acrylic-plate rounded-xl p-4 text-ink">
                <div className="font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-ink/60">
                  Challenge or Re-Underwrite
                </div>
                <p className="mt-1 text-xs text-ink/70">
                  Ask why a creator was skipped, cut the budget, or tighten audit policy.
                </p>

                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    handleRunChallenge();
                  }}
                  className="mt-3 flex gap-2"
                >
                  <input
                    value={challengeInput}
                    onChange={(e) => setChallengeInput(e.target.value)}
                    placeholder="Why not C-007? / Cut to ₹6,00,000"
                    className="w-full rounded-lg border border-ink/20 bg-white px-3 py-2 text-xs text-ink focus:border-cobalt focus:outline-none"
                  />
                  <button
                    type="submit"
                    disabled={busy || !challengeInput.trim()}
                    className="rounded-lg bg-ink px-3 py-2 font-mono text-[10px] uppercase tracking-wider text-gallery hover:bg-cobalt disabled:opacity-50"
                  >
                    Run
                  </button>
                </form>

                <div className="mt-3 flex flex-wrap gap-1.5">
                  {[
                    "Why not C-007?",
                    "Cut the budget to ₹6,00,000",
                    "Avoid VERIFY creators",
                  ].map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      onClick={() => {
                        setChallengeInput(chip);
                        handleRunChallenge(chip);
                      }}
                      className="rounded-full border border-ink/15 bg-white/80 px-2.5 py-1 font-mono text-[10px] text-ink/80 transition hover:border-cobalt hover:text-cobalt"
                    >
                      {chip}
                    </button>
                  ))}
                </div>
              </div>

              {/* Falsifier Watchlist Summary */}
              <div className="vellum-note rounded-xl p-4 text-ink">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-vermilion">
                    <AlertTriangle className="h-3.5 w-3.5" /> Armed Falsifiers ({memo.allocations.length})
                  </div>
                  <StampBadge variant="falsifier-armed" />
                </div>
                <ul className="mt-2 space-y-2 text-[11px] leading-snug text-ink/80">
                  {memo.allocations.slice(0, 4).map((a) => (
                    <li key={a.creator_id}>
                      <strong className="font-mono">{a.creator_id}:</strong> {a.falsifier.rule}
                    </li>
                  ))}
                </ul>
              </div>
            </aside>
          </div>
        </main>
      )}

      {/* =====================================================================
          SCREEN 4 — CHALLENGE & RE-UNDERWRITING VIEW
          ===================================================================== */}
      {stage === "challenge" && memo && challengeResult && (
        <main className="mx-auto max-w-6xl px-4 pb-28 pt-8 sm:px-6">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            className="archival-sheet rounded-2xl border border-ink/15 p-6 text-ink sm:p-8"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-ink/15 pb-4">
              <div>
                <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-cobalt">
                  Screen 4 · Structured Challenge Diff
                </div>
                <h2 className="mt-1 font-serif text-3xl text-ink">
                  Query: &ldquo;{challengeResult.query}&rdquo;
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setStage("memo")}
                className="rounded-full border border-ink/20 px-4 py-1.5 font-mono text-[11px] uppercase tracking-wider text-ink/75 hover:border-ink"
              >
                ← Back to Memo
              </button>
            </div>

            {/* Type A: Creator Comparison Plate ("Why not C-007?") */}
            {challengeResult.challenge_type === "creator_compare" && (
              <div className="mt-6 space-y-6">
                <div className="rounded-lg border border-cobalt/25 bg-cobalt/5 p-4 text-sm leading-relaxed text-ink">
                  <div className="font-mono text-[10px] uppercase tracking-wider text-cobalt">
                    NumberGateway Verified Comparison ({challengeResult.llm_guard_status})
                  </div>
                  <p className="mt-1.5">{challengeResult.explanation}</p>
                </div>

                <div className="grid gap-5 md:grid-cols-2">
                  {[
                    {
                      title: "Challenged Creator",
                      c: challengeResult.target_creator,
                      badge: "CHALLENGED",
                    },
                    {
                      title: "Current Portfolio Pick",
                      c: challengeResult.benchmark_creator,
                      badge: "SELECTED",
                    },
                  ].map(({ title, c, badge }) => (
                    <div key={c.creator_id} className="acrylic-plate rounded-xl p-5">
                      <div className="flex items-center justify-between border-b border-ink/10 pb-2.5">
                        <div>
                          <div className="font-mono text-[9px] uppercase tracking-wider text-ink/50">
                            {title}
                          </div>
                          <div className="font-mono text-lg font-bold text-ink">
                            {c.creator_id} · {c.archetype}
                          </div>
                        </div>
                        <span
                          className={`rounded px-2 py-0.5 font-mono text-[10px] font-semibold ${
                            badge === "SELECTED"
                              ? "bg-cobalt/15 text-cobalt"
                              : "bg-vermilion/15 text-vermilion"
                          }`}
                        >
                          {badge}
                        </span>
                      </div>

                      <div className="mt-4 grid grid-cols-2 gap-3 font-mono text-xs">
                        <div>
                          <div className="text-[9px] uppercase text-ink/50">P50 Expected Views</div>
                          <div className="text-base font-bold">{formatCompact(c.p50_views)}</div>
                          <div className="text-[10px] text-ink/55">
                            [{formatCompact(c.p10_views)}–{formatCompact(c.p90_views)}]
                          </div>
                        </div>
                        <div>
                          <div className="text-[9px] uppercase text-ink/50">Cost / Post (SIM)</div>
                          <div className="text-base font-bold">{formatInr(c.cost_per_post_inr)}</div>
                          <div className="text-[10px] text-ink/55">
                            Risk-Adj ROI: {c.roi_per_1k_inr} / ₹1K
                          </div>
                        </div>
                        <div>
                          <div className="text-[9px] uppercase text-ink/50">Audit Grade</div>
                          <div className="font-semibold">{c.audit.audit_grade}</div>
                        </div>
                        <div>
                          <div className="text-[9px] uppercase text-ink/50">Trend & Topic Fit</div>
                          <div className="font-semibold">
                            {c.trend.tailwind.toUpperCase()} ({(c.topic_match * 100).toFixed(0)}% match)
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-ink/15 pt-4">
                  <div className="font-mono text-xs text-ink/75">
                    Forcing {challengeResult.target_creator.creator_id} into pilot shifts portfolio P50 by{" "}
                    <strong className="text-vermilion">
                      {(challengeResult.net_plan_p50_delta || 0) >= 0 ? "+" : ""}
                      {formatCompact(challengeResult.net_plan_p50_delta || 0)} views
                    </strong>
                    .
                  </div>
                  <div className="flex gap-3">
                    <button
                      type="button"
                      onClick={() => setStage("memo")}
                      className="rounded-full border border-ink/25 px-4 py-2 text-xs font-medium text-ink"
                    >
                      Keep Original Plan
                    </button>
                    <button
                      type="button"
                      onClick={handleApplyRevision}
                      className="rounded-full bg-cobalt px-5 py-2 text-xs font-semibold text-white"
                    >
                      Force Into Pilot & Apply Revision
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Type B: Budget Cut / Policy Re-Underwrite Choreography */}
            {(challengeResult.challenge_type === "budget_reunderwrite" ||
              challengeResult.challenge_type === "policy_reunderwrite") &&
              challengeResult.diff &&
              challengeResult.revised_memo && (
                <div className="mt-6 space-y-6">
                  {/* Tranche Compression Delta Header */}
                  <div className="grid gap-3 rounded-xl border border-ink/15 bg-white/75 p-4 sm:grid-cols-4">
                    <div>
                      <div className="font-mono text-[9px] uppercase text-ink/50">Budget Shift</div>
                      <div className="font-mono text-base font-bold text-ink">
                        {formatInr(challengeResult.diff.old_budget_inr)} →{" "}
                        {formatInr(challengeResult.diff.new_budget_inr)}
                      </div>
                    </div>
                    <div>
                      <div className="font-mono text-[9px] uppercase text-ink/50">Pilot Delta</div>
                      <div className="font-mono text-base font-bold text-cobalt">
                        {challengeResult.diff.pilot_delta_inr >= 0 ? "+" : ""}
                        {formatInr(challengeResult.diff.pilot_delta_inr)}
                      </div>
                    </div>
                    <div>
                      <div className="font-mono text-[9px] uppercase text-ink/50">Scale Delta</div>
                      <div className="font-mono text-base font-bold text-ink">
                        {challengeResult.diff.scale_delta_inr >= 0 ? "+" : ""}
                        {formatInr(challengeResult.diff.scale_delta_inr)}
                      </div>
                    </div>
                    <div>
                      <div className="font-mono text-[9px] uppercase text-ink/50">Expected P50 Lost</div>
                      <div className="font-mono text-base font-bold text-vermilion">
                        {challengeResult.diff.expected_p50_delta >= 0 ? "+" : ""}
                        {formatCompact(challengeResult.diff.expected_p50_delta)} views
                      </div>
                    </div>
                  </div>

                  {/* Animated Compressed Tranche Bar */}
                  <div>
                    <div className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-ink/60">
                      Compressed Tranche Allocation
                    </div>
                    <div className="flex h-4 overflow-hidden rounded-full border border-ink/15">
                      <motion.div
                        initial={{ width: "40%" }}
                        animate={{ width: `${challengeResult.revised_memo.summary.pilot_pct}%` }}
                        transition={{ type: "spring", stiffness: 120, damping: 18 }}
                        className="bg-cobalt"
                      />
                      <motion.div
                        initial={{ width: "45%" }}
                        animate={{ width: `${challengeResult.revised_memo.summary.scale_pct}%` }}
                        transition={{ type: "spring", stiffness: 120, damping: 18 }}
                        className="bg-ink"
                      />
                      <motion.div
                        initial={{ width: "15%" }}
                        animate={{ width: `${challengeResult.revised_memo.summary.reserve_pct}%` }}
                        transition={{ type: "spring", stiffness: 120, damping: 18 }}
                        className="bg-manila"
                      />
                    </div>
                  </div>

                  {/* Shrunk Creators */}
                  {challengeResult.diff.shrunk_creators.length > 0 && (
                    <div className="rounded-xl border border-ink/10 bg-white/60 p-4">
                      <div className="font-mono text-[10px] uppercase tracking-wider text-ink/60">
                        Tranches Scaled Down
                      </div>
                      <div className="mt-2 grid gap-2 sm:grid-cols-2">
                        {challengeResult.diff.shrunk_creators.map((s) => (
                          <div
                            key={s.creator_id}
                            className="flex items-center justify-between rounded border border-ink/10 bg-gallery px-3 py-2 font-mono text-xs"
                          >
                            <span className="font-bold">{s.creator_id}</span>
                            <span>
                              {formatInr(s.old_amount_inr)} → {formatInr(s.new_amount_inr)} (
                              <span className="text-vermilion">{formatInr(s.delta_inr)}</span>)
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Dropped Creators Tray (never silently vanished!) */}
                  {challengeResult.diff.dropped_creators.length > 0 && (
                    <div>
                      <div className="mb-2 font-mono text-[10px] font-bold uppercase tracking-wider text-vermilion">
                        Dropped / Counterfactual Tray ({challengeResult.diff.dropped_creators.length})
                      </div>
                      <div className="grid gap-4 md:grid-cols-2">
                        {challengeResult.diff.dropped_creators.map((dc, idx) => (
                          <AllocationCard
                            key={dc.creator_id}
                            alloc={dc}
                            index={idx}
                            dropped
                            highlightLabels={highlightLabels}
                          />
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap justify-end gap-3 border-t border-ink/15 pt-4">
                    <button
                      type="button"
                      onClick={() => setStage("memo")}
                      className="rounded-full border border-ink/25 px-5 py-2 text-xs font-medium text-ink"
                    >
                      Keep Original ({formatInr(challengeResult.diff.old_budget_inr)})
                    </button>
                    <button
                      type="button"
                      onClick={handleApplyRevision}
                      className="rounded-full bg-vermilion px-6 py-2 text-xs font-semibold text-white shadow"
                    >
                      Apply Revision ({formatInr(challengeResult.diff.new_budget_inr)})
                    </button>
                  </div>
                </div>
              )}
          </motion.div>
        </main>
      )}

      {/* =====================================================================
          SCREEN 5 — APPROVAL & CHECKPOINT SCHEDULE
          ===================================================================== */}
      {stage === "approval" && memo && (
        <main className="mx-auto max-w-4xl px-4 pb-28 pt-8 sm:px-6">
          <motion.div
            animate={stampImpact ? { scale: [1, 0.992, 1] } : {}}
            transition={{ duration: 0.25 }}
            className="archival-sheet relative rounded-2xl border border-ink/15 p-6 text-ink sm:p-8"
          >
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/15 pb-5">
              <div>
                <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink/55">
                  Screen 5 · Approval & Tranche Release Protocol
                </div>
                <h2 className="mt-1 font-serif text-3xl text-ink">
                  Checkpoint Schedule & Pilot Lock
                </h2>
              </div>
              <motion.div
                initial={false}
                animate={isApproved ? { scale: [1.25, 1], rotate: -4 } : { scale: 1, rotate: -2 }}
                className={`rubber-stamp rounded px-3.5 py-1.5 font-mono text-xs font-bold ${
                  isApproved ? "border-vermilion text-vermilion" : "border-ink/40 text-ink/55"
                }`}
              >
                {isApproved ? `UNDERWRITTEN · ${memo.version}` : "PENDING PILOT LOCK"}
              </motion.div>
            </div>

            {/* Vertical Forensic Checkpoint Timeline */}
            <div className="mt-6 space-y-4">
              {memo.checkpoints.map((cp, idx) => (
                <div
                  key={cp.phase}
                  className="relative flex gap-4 rounded-xl border border-ink/15 bg-white/70 p-4"
                >
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-ink font-mono text-xs font-bold text-gallery">
                    {idx + 1}
                  </div>
                  <div>
                    <div className="font-mono text-xs font-bold uppercase tracking-wider text-cobalt">
                      {cp.phase}
                    </div>
                    <div className="mt-1 text-sm font-medium text-ink">{cp.rule}</div>
                    <div className="mt-1 font-mono text-[11px] text-ink/60">
                      Gate: {cp.threshold}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Falsifier Watchlist */}
            <div className="mt-6 rounded-xl border border-vermilion/25 bg-vermilion/5 p-4">
              <div className="font-mono text-[10px] font-bold uppercase tracking-wider text-vermilion">
                Falsifier Watchlist (Automatic Scale Freeze Rules)
              </div>
              <div className="mt-2 space-y-1.5 text-xs text-ink/85">
                {memo.allocations.map((a) => (
                  <div key={a.creator_id}>
                    <span className="font-mono font-bold">{a.creator_id}:</span> {a.falsifier.rule}
                  </div>
                ))}
              </div>
            </div>

            <div className="mt-7 flex flex-wrap items-center justify-between gap-3 border-t border-ink/15 pt-5">
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setStage("memo")}
                  className="rounded-full border border-ink/20 px-4 py-2 font-mono text-[11px] uppercase tracking-wider text-ink/75"
                >
                  ← Back to Memo
                </button>
                <a
                  href={`${API_BASE}/api/memo/${memo.memo_id}/pdf`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-full border border-ink/25 bg-white px-4 py-2 font-mono text-[11px] uppercase tracking-wider text-ink hover:border-cobalt hover:text-cobalt"
                >
                  <Download className="h-3.5 w-3.5" /> Download Dossier PDF
                </a>
              </div>

              <button
                type="button"
                onClick={handleApprovePlan}
                disabled={busy}
                className="inline-flex items-center gap-2 rounded-full bg-vermilion px-6 py-2.5 text-sm font-semibold text-white shadow-lg transition hover:bg-vermilion/90"
              >
                {isApproved ? (
                  <>
                    <CheckCircle2 className="h-4 w-4" /> Pilot Locked ({memo.version})
                  </>
                ) : (
                  <>
                    <Stamp className="h-4 w-4" /> Approve & Lock Pilot Tranche
                  </>
                )}
              </button>
            </div>
          </motion.div>
        </main>
      )}

      {/* Bottom Sticky Action Bar on Memo/Challenge */}
      {memo && (stage === "memo" || stage === "challenge") && (
        <div className="fixed bottom-4 left-1/2 z-30 w-[94%] max-w-2xl -translate-x-1/2">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-full border border-white/15 bg-obsidian/92 px-4 py-2.5 text-gallery shadow-2xl backdrop-blur-xl">
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                onClick={() => handleRunChallenge("Why not C-007?")}
                className="inline-flex items-center gap-1 rounded-full border border-white/15 px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider text-white/85 hover:border-cobaltglow"
              >
                <GitCompareArrows className="h-3 w-3" /> Challenge Pick
              </button>
              <button
                type="button"
                onClick={() => handleRunChallenge("Cut the budget to ₹6,00,000")}
                className="inline-flex items-center gap-1 rounded-full border border-white/15 px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider text-white/85 hover:border-cobaltglow"
              >
                <Scissors className="h-3 w-3" /> Cut to ₹6L
              </button>
              <button
                type="button"
                onClick={() => setJudgeOpen(true)}
                className="hidden items-center gap-1 rounded-full border border-white/15 px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider text-cobaltglow hover:border-cobaltglow sm:inline-flex"
              >
                <ShieldCheck className="h-3 w-3" /> Provenance
              </button>
            </div>

            <button
              type="button"
              onClick={() => setStage("approval")}
              className="inline-flex items-center gap-1.5 rounded-full bg-vermilion px-4 py-1.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-white hover:bg-vermilion/90"
            >
              <Lock className="h-3 w-3" /> Approve Plan →
            </button>
          </div>
        </div>
      )}

      {/* Judge Mode Forensic X-Ray Drawer */}
      <AnimatePresence>
        {judgeOpen && (
          <JudgeModeDrawer
            open={judgeOpen}
            onClose={() => setJudgeOpen(false)}
            memo={memo}
            activeReceipt={activeReceipt}
            highlightLabels={highlightLabels}
            onToggleLabels={() => setHighlightLabels((v) => !v)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
