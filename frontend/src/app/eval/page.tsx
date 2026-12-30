"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowLeft, CheckCircle2, AlertTriangle } from "lucide-react";
import { fetchEvalBundle, formatInr } from "@/lib/api";

export default function EvalPage() {
  const [bundle, setBundle] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchEvalBundle()
      .then(setBundle)
      .catch((e) => setError(e?.message || "Failed to fetch /api/eval"));
  }, []);

  const ev = bundle?.eval_results;
  const meta = bundle?.model_metadata;
  const calData =
    ev?.calibration_curve?.map((c: any) => ({
      nominal: Math.round(c.nominal * 100),
      ideal: Math.round(c.nominal * 100),
      empirical: Math.round(c.empirical * 1000) / 10,
    })) || [];

  const baselineRows = ev?.baselines
    ? [
        {
          model: "Influencer Intel (Quantile GBDT)",
          mae: ev.baselines.influencer_intel_quantile_gbdt.mae,
          rmse: ev.baselines.influencer_intel_quantile_gbdt.rmse,
          cov: Math.round(ev.baselines.influencer_intel_quantile_gbdt.coverage_80 * 1000) / 10,
        },
        {
          model: "Creator Recent Average",
          mae: ev.baselines.creator_recent_average.mae,
          rmse: ev.baselines.creator_recent_average.rmse,
          cov: Math.round(ev.baselines.creator_recent_average.coverage_80 * 1000) / 10,
        },
        {
          model: "LLM Zero-Shot Heuristic",
          mae: ev.baselines.llm_zero_shot_heuristic.mae,
          rmse: ev.baselines.llm_zero_shot_heuristic.rmse,
          cov: Math.round(ev.baselines.llm_zero_shot_heuristic.coverage_80 * 1000) / 10,
        },
      ]
    : [];

  return (
    <div className="min-h-screen bg-obsidian px-4 py-8 text-gallery sm:px-8">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/15 pb-4">
          <div>
            <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-cobaltglow">
              Spend It Right · Evaluation & Ablation Module
            </div>
            <h1 className="mt-1 font-serif text-3xl text-white">
              Temporal Holdout, Calibration & Ablation Verification
            </h1>
          </div>
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 rounded-full border border-white/20 px-4 py-1.5 font-mono text-xs text-white/80 hover:border-white"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Desk
          </Link>
        </div>

        {error && (
          <div className="rounded-lg border border-vermilion/50 bg-vermilion/15 p-4 text-sm text-vermilion">
            {error}
          </div>
        )}

        {ev && (
          <>
            {/* 1. Temporal Test & Exclusion Card */}
            <div className="grid gap-4 sm:grid-cols-4">
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <div className="font-mono text-[10px] uppercase text-white/50">Temporal MAE</div>
                <div className="mt-1 font-mono text-2xl font-bold text-white">{ev.temporal_test.mae_log_views}</div>
                <div className="font-mono text-[11px] text-white/55">log(views)</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <div className="font-mono text-[10px] uppercase text-white/50">Temporal RMSE</div>
                <div className="mt-1 font-mono text-2xl font-bold text-white">{ev.temporal_test.rmse_log_views}</div>
                <div className="font-mono text-[11px] text-white/55">vs {ev.baselines.creator_recent_average.rmse} avg baseline</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <div className="font-mono text-[10px] uppercase text-white/50">80% CI Coverage</div>
                <div className="mt-1 font-mono text-2xl font-bold text-trusted">
                  {(ev.temporal_test.coverage_80_actual * 100).toFixed(1)}%
                </div>
                <div className="font-mono text-[11px] text-white/55">{ev.temporal_test.test_rows} future posts</div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <div className="font-mono text-[10px] uppercase text-white/50">Ablation Budget Shift</div>
                <div className="mt-1 font-mono text-2xl font-bold text-vermilion">
                  {ev.ablation.budget_reallocated_pct}%
                </div>
                <div className="font-mono text-[11px] text-white/55">
                  {formatInr(ev.ablation.budget_reallocated_inr)} reallocated
                </div>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              {/* Calibration Chart */}
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-5">
                <h2 className="font-mono text-xs uppercase tracking-wider text-white/75">
                  3. Quantile Calibration Plot (Nominal vs Empirical)
                </h2>
                <div className="mt-4 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={calData}>
                      <CartesianGrid stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
                      <XAxis dataKey="nominal" stroke="#9ca3af" fontSize={11} unit="%" />
                      <YAxis stroke="#9ca3af" fontSize={11} unit="%" domain={[0, 100]} />
                      <Tooltip contentStyle={{ backgroundColor: "#111114", border: "1px solid rgba(255,255,255,0.15)" }} />
                      <ReferenceLine y={80} stroke="rgba(255,255,255,0.2)" strokeDasharray="4 4" />
                      <Line type="monotone" dataKey="ideal" stroke="#6b7280" strokeDasharray="5 5" dot={false} />
                      <Line type="monotone" dataKey="empirical" stroke="#C83E2B" strokeWidth={2.5} dot={{ r: 4 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Baseline Chart */}
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-5">
                <h2 className="font-mono text-xs uppercase tracking-wider text-white/75">
                  2. Temporal Error vs Baselines (Lower is Better)
                </h2>
                <div className="mt-4 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={baselineRows}>
                      <CartesianGrid stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
                      <XAxis dataKey="model" stroke="#9ca3af" fontSize={10} />
                      <YAxis stroke="#9ca3af" fontSize={11} />
                      <Tooltip contentStyle={{ backgroundColor: "#111114", border: "1px solid rgba(255,255,255,0.15)" }} />
                      <Bar dataKey="mae" fill="#4F8CFF" name="MAE" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="rmse" fill="#C83E2B" name="RMSE" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Plan Backtest & Ablation */}
            <div className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-5 space-y-2.5 text-sm">
                <div className="flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-trusted">
                  <CheckCircle2 className="h-4 w-4" /> 4. Held-Out Plan Backtest
                </div>
                <p className="text-white/80">
                  <strong>Underwritten Plan:</strong> {ev.plan_backtest.underwritten_realized_engagements.toLocaleString()} realized engagements across 5 diversified creators ({formatInr(ev.plan_backtest.underwritten_spend_inr)}).
                </p>
                <p className="text-white/80">
                  <strong>Top-Follower Baseline:</strong> {ev.plan_backtest.top_follower_realized_engagements.toLocaleString()} realized engagements ({formatInr(ev.plan_backtest.top_follower_spend_inr)}).
                </p>
                <p className="text-xs text-white/65">
                  <strong>Where Plan Loses (Honest Reporting):</strong> {ev.plan_backtest.where_plan_loses}
                </p>
              </div>

              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-5 space-y-2.5 text-sm">
                <div className="flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-vermilion">
                  <AlertTriangle className="h-4 w-4" /> 5. Ablation & Failure Report
                </div>
                <p className="text-white/80">
                  Shuffling Influencer Intel predictions drops creator Jaccard similarity to{" "}
                  <strong>{ev.ablation.creator_jaccard_similarity}</strong> and reallocates{" "}
                  <strong>{formatInr(ev.ablation.budget_reallocated_inr)}</strong> ({ev.ablation.budget_reallocated_pct}%).
                </p>
                <p className="text-xs text-white/65">{ev.failure_report.honest_note}</p>
                <p className="font-mono text-[11px] text-verify">
                  Excluded post-hoc fields: {meta?.flagged_post_hoc_excluded_fields?.join(", ")}
                </p>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
