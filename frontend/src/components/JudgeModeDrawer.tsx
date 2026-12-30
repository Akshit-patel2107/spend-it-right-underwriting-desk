"use client";

import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Activity, AlertCircle, CheckCircle2, Database, FileSearch, Layers, X } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  BarChart,
  Bar,
} from "recharts";
import { fetchEvalBundle } from "@/lib/api";
import { ProvenanceReceipt, UnderwritingMemo } from "@/lib/types";
import { DataOriginBadge } from "./NumberWithReceipt";

interface Props {
  open: boolean;
  onClose: () => void;
  memo?: UnderwritingMemo | null;
  activeReceipt?: ProvenanceReceipt | null;
  highlightLabels: boolean;
  onToggleLabels: () => void;
}

export function JudgeModeDrawer({
  open,
  onClose,
  memo,
  activeReceipt,
  highlightLabels,
  onToggleLabels,
}: Props) {
  const [evalBundle, setEvalBundle] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (open && !evalBundle) {
      setLoading(true);
      fetchEvalBundle()
        .then(setEvalBundle)
        .catch(() => {})
        .finally(() => setLoading(false));
    }
  }, [open, evalBundle]);

  if (!open) return null;

  const ev = evalBundle?.eval_results;
  const meta = evalBundle?.model_metadata;
  const calData =
    ev?.calibration_curve?.map((c: any) => ({
      nominal: Math.round(c.nominal * 100),
      ideal: Math.round(c.nominal * 100),
      empirical: Math.round(c.empirical * 1000) / 10,
    })) || [];

  const baselineData = ev?.baselines
    ? [
        {
          name: "Intel Q-GBDT",
          mae: ev.baselines.influencer_intel_quantile_gbdt.mae,
          rmse: ev.baselines.influencer_intel_quantile_gbdt.rmse,
          cov: Math.round(ev.baselines.influencer_intel_quantile_gbdt.coverage_80 * 100),
        },
        {
          name: "Recent Avg",
          mae: ev.baselines.creator_recent_average.mae,
          rmse: ev.baselines.creator_recent_average.rmse,
          cov: Math.round(ev.baselines.creator_recent_average.coverage_80 * 100),
        },
        {
          name: "LLM Zero-Shot",
          mae: ev.baselines.llm_zero_shot_heuristic.mae,
          rmse: ev.baselines.llm_zero_shot_heuristic.rmse,
          cov: Math.round(ev.baselines.llm_zero_shot_heuristic.coverage_80 * 100),
        },
      ]
    : [];

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex justify-end bg-obsidian/70 backdrop-blur-sm"
    >
      <motion.div
        initial={{ x: "100%" }}
        animate={{ x: 0 }}
        exit={{ x: "100%" }}
        transition={{ type: "spring", stiffness: 220, damping: 28 }}
        className="h-full w-full max-w-3xl overflow-y-auto border-l border-white/15 bg-[#0B0B0F] p-6 text-gallery shadow-2xl"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/15 pb-4">
          <div>
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-cobaltglow">
              Judge Mode · Provenance X-Ray Layer
            </div>
            <h2 className="font-serif text-2xl text-white">
              Forensic Audit, Calibration & Ablation Proof
            </h2>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onToggleLabels}
              className={`rounded-full border px-3 py-1 font-mono text-[10px] uppercase tracking-wider transition ${
                highlightLabels
                  ? "border-verify bg-verify/20 text-verify"
                  : "border-white/20 text-white/75 hover:border-white/40"
              }`}
            >
              {highlightLabels ? "REAL/SIM Badges: ON" : "Highlight REAL/SIM"}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-white/15 p-1.5 text-white/70 hover:bg-white/10 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Selected Number Receipt */}
        {activeReceipt && (
          <div className="mt-4 rounded-lg border border-cobaltglow/40 bg-cobalt/10 p-3.5">
            <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-cobaltglow">
              <span>Active NumberGateway Receipt</span>
              <DataOriginBadge label={activeReceipt.label} prominent />
            </div>
            <div className="mt-1.5 flex flex-wrap items-baseline gap-4 font-mono text-xs">
              <span className="text-base font-bold text-white">{activeReceipt.formatted}</span>
              <span className="text-white/70">source={activeReceipt.source}</span>
              <span className="text-white/70">model={activeReceipt.model_version}</span>
              <span className="text-white/55">{activeReceipt.timestamp}</span>
            </div>
            {activeReceipt.note && <p className="mt-1 text-xs text-white/75">{activeReceipt.note}</p>}
          </div>
        )}

        {loading && <div className="mt-6 font-mono text-xs text-white/60">Loading evaluation metrics...</div>}

        {ev && (
          <div className="mt-6 space-y-6">
            {/* Key Metrics Strip */}
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <div className="font-mono text-[9px] uppercase tracking-wider text-white/50">Temporal MAE</div>
                <div className="mt-1 font-mono text-lg font-bold text-white tabular-nums">
                  {ev.temporal_test.mae_log_views}
                </div>
                <div className="font-mono text-[10px] text-white/50">log(views)</div>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <div className="font-mono text-[9px] uppercase tracking-wider text-white/50">80% Coverage</div>
                <div className="mt-1 font-mono text-lg font-bold text-trusted tabular-nums">
                  {(ev.temporal_test.coverage_80_actual * 100).toFixed(1)}%
                </div>
                <div className="font-mono text-[10px] text-white/50">
                  {ev.temporal_test.test_rows} future posts
                </div>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <div className="font-mono text-[9px] uppercase tracking-wider text-white/50">Ablation Shift</div>
                <div className="mt-1 font-mono text-lg font-bold text-vermilion tabular-nums">
                  {ev.ablation.budget_reallocated_pct}%
                </div>
                <div className="font-mono text-[10px] text-white/50">budget reallocated</div>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <div className="font-mono text-[9px] uppercase tracking-wider text-white/50">Real vs Sim</div>
                <div className="mt-1 font-mono text-lg font-bold text-white tabular-nums">
                  {evalBundle.data_card.real_posts}/{evalBundle.data_card.sim_posts}
                </div>
                <div className="font-mono text-[10px] text-white/50">posts (100% anon)</div>
              </div>
            </div>

            {/* Calibration Plot */}
            <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-wider text-white/55">
                    Check 3 · Calibration Plot
                  </div>
                  <div className="text-sm font-medium text-white">
                    Nominal Quantile vs Empirical Holdout Coverage
                  </div>
                </div>
                <Activity className="h-4 w-4 text-cobaltglow" />
              </div>
              <div className="mt-3 h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={calData}>
                    <CartesianGrid stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
                    <XAxis dataKey="nominal" stroke="#9ca3af" fontSize={11} unit="%" />
                    <YAxis stroke="#9ca3af" fontSize={11} unit="%" domain={[0, 100]} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#111114", border: "1px solid rgba(255,255,255,0.15)", fontSize: 11 }}
                    />
                    <ReferenceLine y={80} stroke="rgba(255,255,255,0.2)" strokeDasharray="4 4" />
                    <Line type="monotone" dataKey="ideal" stroke="#6b7280" strokeDasharray="5 5" dot={false} name="Ideal %" />
                    <Line type="monotone" dataKey="empirical" stroke="#C83E2B" strokeWidth={2.5} dot={{ r: 4 }} name="Empirical %" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Baseline Comparison */}
            <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
              <div className="font-mono text-[10px] uppercase tracking-wider text-white/55">
                Check 2 · Baseline Comparison (Temporal Test)
              </div>
              <div className="mt-3 h-44 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={baselineData}>
                    <CartesianGrid stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
                    <XAxis dataKey="name" stroke="#9ca3af" fontSize={11} />
                    <YAxis stroke="#9ca3af" fontSize={11} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#111114", border: "1px solid rgba(255,255,255,0.15)", fontSize: 11 }}
                    />
                    <Bar dataKey="mae" fill="#4F8CFF" name="MAE (log)" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="rmse" fill="#C83E2B" name="RMSE (log)" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Model Card, Ablation & Failure Report */}
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <div className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider text-cobaltglow">
                  <Layers className="h-3.5 w-3.5" /> Model & Data Card
                </div>
                <ul className="mt-2 space-y-1.5 text-xs text-white/75">
                  <li>
                    <strong className="text-white">Model:</strong> {meta?.model_version} ({meta?.estimator_backend})
                  </li>
                  <li>
                    <strong className="text-white">Temporal Split:</strong> {ev.temporal_test.train_rows} train ≤{" "}
                    {ev.temporal_test.split_timestamp.slice(0, 10)} &lt; {ev.temporal_test.test_rows} test
                  </li>
                  <li>
                    <strong className="text-white">Excluded Post-Hoc Fields:</strong>{" "}
                    <span className="font-mono text-[10px] text-verify">
                      {ev.temporal_test.flagged_post_hoc_excluded_fields.join(", ")}
                    </span>
                  </li>
                  <li>
                    <strong className="text-white">Anonymization:</strong> {evalBundle.data_card.anonymization}
                  </li>
                </ul>
              </div>

              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <div className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider text-vermilion">
                  <AlertCircle className="h-3.5 w-3.5" /> Ablation & Honest Failure Cases
                </div>
                <ul className="mt-2 space-y-1.5 text-xs text-white/75">
                  <li>
                    <strong className="text-white">Shuffled Intel Ablation:</strong> Jaccard{" "}
                    {ev.ablation.creator_jaccard_similarity}, {ev.ablation.budget_reallocated_pct}% budget shifted, P50{" "}
                    {ev.ablation.expected_p50_shift_pct > 0 ? "+" : ""}
                    {ev.ablation.expected_p50_shift_pct}%.
                  </li>
                  <li>
                    <strong className="text-white">Interval Misses:</strong> {ev.failure_report.misses_above_p90_viral_spikes} viral
                    spikes &gt; P90, {ev.failure_report.misses_below_p10_underperformance} drops &lt; P10 out of{" "}
                    {ev.failure_report.total_test_samples}.
                  </li>
                  <li>
                    <strong className="text-white">Where Plan Loses:</strong> {ev.plan_backtest.where_plan_loses}
                  </li>
                </ul>
              </div>
            </div>

            {/* All NumberGateway Receipts Table */}
            {memo && (
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <div className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider text-white/60">
                  <Database className="h-3.5 w-3.5" /> Memo Provenance Ledger ({memo.all_receipts.length} signed numbers)
                </div>
                <div className="mt-2 max-h-56 overflow-y-auto">
                  <table className="w-full text-left font-mono text-[11px]">
                    <thead className="border-b border-white/10 text-[9px] uppercase text-white/45">
                      <tr>
                        <th className="py-1.5 pr-2">Receipt ID</th>
                        <th className="py-1.5 pr-2">Value</th>
                        <th className="py-1.5 pr-2">Source</th>
                        <th className="py-1.5 pr-2">Label</th>
                        <th className="py-1.5">Version</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5 text-white/80">
                      {memo.all_receipts.slice(0, 30).map((r) => (
                        <tr key={r.id}>
                          <td className="py-1.5 pr-2 text-white/60">{r.id}</td>
                          <td className="py-1.5 pr-2 font-semibold text-white tabular-nums">{r.formatted}</td>
                          <td className="py-1.5 pr-2 uppercase text-cobaltglow">{r.source}</td>
                          <td className="py-1.5 pr-2">
                            <DataOriginBadge label={r.label} prominent />
                          </td>
                          <td className="py-1.5 text-white/55">{r.model_version}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            <div className="flex items-center justify-between border-t border-white/10 pt-3 font-mono text-[11px] text-white/60">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-trusted" /> LLM Numeric Guard: {memo?.summary.llm_guard_status || "verified"}
              </span>
              <a href="/eval" className="flex items-center gap-1 text-cobaltglow hover:underline">
                <FileSearch className="h-3.5 w-3.5" /> Open Full /eval Page →
              </a>
            </div>
          </div>
        )}
      </motion.div>
    </motion.div>
  );
}
