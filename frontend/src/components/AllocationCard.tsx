"use client";

import React from "react";
import { motion } from "framer-motion";
import { AlertTriangle, ArrowDownRight, ArrowRight, ArrowUpRight, ShieldAlert, ShieldCheck, ShieldQuestion } from "lucide-react";
import { CreatorAllocation, ProvenanceReceipt } from "@/lib/types";
import { formatCompact, formatInr } from "@/lib/api";
import { CreatorCategoryPlate } from "./CreatorCategoryPlate";
import { DataOriginBadge, NumberWithReceipt } from "./NumberWithReceipt";
import { StampBadge } from "./StampBadge";
import { MOTION_TIMINGS, SPRING_TACTILE } from "@/lib/motion";

interface Props {
  alloc: CreatorAllocation;
  index: number;
  highlightLabels?: boolean;
  dropped?: boolean;
  onChallenge?: (creatorId: string) => void;
  onInspectReceipt?: (receipt: ProvenanceReceipt) => void;
}

export function AllocationCard({
  alloc,
  index,
  highlightLabels = false,
  dropped = false,
  onChallenge,
  onInspectReceipt,
}: Props) {
  const gradeStyle =
    alloc.audit_grade === "TRUSTED"
      ? "border-trusted/40 bg-trusted/10 text-trusted"
      : alloc.audit_grade === "VERIFY"
      ? "border-verify/45 bg-verify/15 text-verify"
      : "border-highrisk/45 bg-highrisk/15 text-highrisk";

  const GradeIcon =
    alloc.audit_grade === "TRUSTED"
      ? ShieldCheck
      : alloc.audit_grade === "VERIFY"
      ? ShieldQuestion
      : ShieldAlert;

  const TrendIcon =
    alloc.trend.tailwind === "growing"
      ? ArrowUpRight
      : alloc.trend.tailwind === "fading"
      ? ArrowDownRight
      : ArrowRight;

  const trendColor =
    alloc.trend.tailwind === "growing"
      ? "text-trusted"
      : alloc.trend.tailwind === "fading"
      ? "text-highrisk"
      : "text-ink/70";

  // Normalize P10..P50..P90 whisker bar
  const span = Math.max(alloc.p90_views - alloc.p10_views, 1);
  const p50Pct = Math.min(85, Math.max(15, ((alloc.p50_views - alloc.p10_views) / span) * 100));

  // Sparkline normalization
  const sVals = alloc.trend.series?.length ? alloc.trend.series : [80, 84, 88, 92, 95];
  const sMin = Math.min(...sVals);
  const sMax = Math.max(...sVals);
  const sRange = Math.max(sMax - sMin, 1);
  const sparkPts = sVals
    .map((v, i) => {
      const x = (i / Math.max(sVals.length - 1, 1)) * 72;
      const y = 20 - ((v - sMin) / sRange) * 16;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <motion.article
      layout
      initial={{ opacity: 0, y: 18 }}
      animate={{ opacity: dropped ? 0.58 : 1, y: 0 }}
      transition={{ ...SPRING_TACTILE, delay: index * MOTION_TIMINGS.cardStaggerSec }}
      className={`acrylic-plate relative overflow-hidden rounded-xl p-4 sm:p-5 text-ink ${
        dropped ? "grayscale" : ""
      }`}
    >
      {dropped && (
        <div className="pointer-events-none absolute right-6 top-6">
          <StampBadge variant="dropped" />
        </div>
      )}
      {!dropped && alloc.audit_grade === "VERIFY" && (
        <div className="pointer-events-none absolute right-5 top-16 opacity-80">
          <StampBadge variant="verify-scale" />
        </div>
      )}

      {/* Top row: Anonymized ID + Plate + Spend + Audit Grade */}
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-ink/10 pb-3.5">
        <div className="flex items-center gap-3">
          <CreatorCategoryPlate
            creatorId={alloc.creator_id}
            contentType={alloc.content_type}
            archetype={alloc.archetype}
          />
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-bold tracking-[0.08em] text-ink">
                {alloc.creator_id}
              </span>
              <span className="rounded bg-ink/5 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-ink/70">
                {alloc.content_type}
              </span>
              <DataOriginBadge label={alloc.data_label} prominent={highlightLabels} />
              <DataOriginBadge label="SIM" prominent={highlightLabels} />
            </div>
            <div className="mt-0.5 text-sm font-medium text-ink/85">{alloc.archetype}</div>
            <div className="mt-1 flex flex-wrap gap-1">
              {alloc.topic_tags.map((t) => (
                <span
                  key={t}
                  className="rounded-full border border-ink/10 bg-vellum px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider text-ink/65"
                >
                  #{t}
                </span>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-col items-end gap-1.5">
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.08em] ${gradeStyle}`}
          >
            <GradeIcon className="h-3 w-3" />
            Audit: {alloc.audit_grade}
          </span>
          <div className="text-right">
            <div className="font-mono text-[9px] uppercase tracking-wider text-ink/50">
              Total Allocation ({alloc.total_posts} post{alloc.total_posts > 1 ? "s" : ""})
            </div>
            <div className="font-mono text-base font-bold text-ink">
              <NumberWithReceipt
                display={formatInr(alloc.total_amount_inr)}
                receipt={alloc.receipts.spend}
                highlightLabels={highlightLabels}
                onInspect={onInspectReceipt}
              />
            </div>
          </div>
        </div>
      </div>

      {/* 1. Forecast Range P10 / P50 / P90 + 3. Trend Tailwind */}
      <div className="mt-3.5 grid gap-4 md:grid-cols-12">
        <div className="md:col-span-7">
          <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-ink/55">
            <span>1. Forecast Range (80% CI Views)</span>
            <span className="text-ink/70">Eng. Rate ~{(alloc.median_eng_rate * 100).toFixed(1)}%</span>
          </div>
          <div className="mt-1.5 flex items-baseline gap-2.5">
            <span className="font-mono text-xl font-bold text-ink">
              <NumberWithReceipt
                display={formatCompact(alloc.p50_views)}
                receipt={alloc.receipts.p50}
                highlightLabels={highlightLabels}
                onInspect={onInspectReceipt}
              />
            </span>
            <span className="font-mono text-[11px] text-ink/60">P50 expected</span>
          </div>

          {/* P10 — P50 — P90 Whisker */}
          <div className="mt-2">
            <div className="relative h-2 w-full rounded-full bg-ink/10">
              <div
                className="absolute inset-y-0 left-[8%] right-[8%] rounded-full bg-cobalt/25"
              />
              <div
                className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-cobalt shadow"
                style={{ left: `${p50Pct}%` }}
              />
            </div>
            <div className="mt-1 flex justify-between font-mono text-[10px] text-ink/65">
              <span>
                P10:{" "}
                <NumberWithReceipt
                  display={formatCompact(alloc.p10_views)}
                  receipt={alloc.receipts.p10}
                  highlightLabels={highlightLabels}
                  onInspect={onInspectReceipt}
                />
              </span>
              <span>
                P90:{" "}
                <NumberWithReceipt
                  display={formatCompact(alloc.p90_views)}
                  receipt={alloc.receipts.p90}
                  highlightLabels={highlightLabels}
                  onInspect={onInspectReceipt}
                />
              </span>
            </div>
          </div>
        </div>

        {/* 3. Trend Tailwind */}
        <div className="flex flex-col justify-between rounded-lg border border-ink/10 bg-gallery/80 p-2.5 md:col-span-5">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[9px] uppercase tracking-wider text-ink/55">
              3. Trend Tailwind
            </span>
            <span className={`inline-flex items-center gap-0.5 font-mono text-[11px] font-semibold uppercase ${trendColor}`}>
              <TrendIcon className="h-3.5 w-3.5" />
              {alloc.trend.tailwind}{" "}
              <NumberWithReceipt
                display={`${alloc.trend.momentum_score >= 0 ? "+" : ""}${alloc.trend.momentum_score.toFixed(2)}`}
                receipt={alloc.receipts.trend}
                highlightLabels={highlightLabels}
                onInspect={onInspectReceipt}
              />
            </span>
          </div>
          <div className="mt-1.5 flex items-end justify-between gap-2">
            <svg width="74" height="24" className="overflow-visible">
              <polyline
                fill="none"
                stroke={alloc.trend.tailwind === "fading" ? "#B8323C" : "#2F6FED"}
                strokeWidth="1.6"
                points={sparkPts}
              />
            </svg>
            <span className="font-mono text-[10px] text-ink/60 tabular-nums">
              3–4w: {alloc.trend.growth_interval_pct[0] > 0 ? "+" : ""}
              {alloc.trend.growth_interval_pct[0]}% to {alloc.trend.growth_interval_pct[2] > 0 ? "+" : ""}
              {alloc.trend.growth_interval_pct[2]}%
            </span>
          </div>
        </div>
      </div>

      {/* 2. Audit Note + 4. Tranche Rule */}
      <div className="mt-3 grid gap-2.5 border-t border-ink/10 pt-3 sm:grid-cols-2">
        <div className="rounded-md bg-gallery/90 px-3 py-2">
          <div className="font-mono text-[9px] uppercase tracking-wider text-ink/50">
            2. Audit Diagnostic (Non-Accusatory)
          </div>
          <div className="mt-0.5 text-xs leading-snug text-ink/80">
            {alloc.audit_flags[0]}
          </div>
        </div>
        <div className="rounded-md border border-cobalt/20 bg-cobalt/5 px-3 py-2">
          <div className="font-mono text-[9px] uppercase tracking-wider text-cobalt">
            4. Tranche Rule
          </div>
          <div className="mt-0.5 text-xs font-medium leading-snug text-ink/90">
            {alloc.tranche_rule}
          </div>
        </div>
      </div>

      {/* 5. Regret Counterfactual + 6. Falsifier */}
      <div className="mt-2.5 grid gap-2.5 sm:grid-cols-2">
        <div className="rounded-md border border-ink/10 bg-vellum/80 px-3 py-2">
          <div className="font-mono text-[9px] uppercase tracking-wider text-ink/55">
            5. Regret Counterfactual (vs {alloc.regret_counterfactual.baseline_creator_id})
          </div>
          <div className="mt-0.5 text-xs leading-snug text-ink/80">
            Same{" "}
            <NumberWithReceipt
              display={formatInr(alloc.total_amount_inr)}
              receipt={alloc.receipts.spend}
              highlightLabels={highlightLabels}
              onInspect={onInspectReceipt}
            />{" "}
            on top-followed {alloc.regret_counterfactual.baseline_creator_id} yields{" "}
            <NumberWithReceipt
              display={formatCompact(alloc.regret_counterfactual.baseline_equiv_p50_views)}
              receipt={alloc.receipts.regret}
              highlightLabels={highlightLabels}
              onInspect={onInspectReceipt}
            />{" "}
            P50 views.
          </div>
        </div>
        <div className="rounded-md border border-vermilion/25 bg-vermilion/5 px-3 py-2">
          <div className="flex items-center gap-1 font-mono text-[9px] uppercase tracking-wider text-vermilion">
            <AlertTriangle className="h-3 w-3" /> 6. Falsifier (Stop-Loss Trigger)
          </div>
          <div className="mt-0.5 text-xs leading-snug text-ink/85">
            If Post 1 &lt;{" "}
            <NumberWithReceipt
              display={formatCompact(alloc.falsifier.views_threshold)}
              receipt={alloc.receipts.falsifier_views}
              highlightLabels={highlightLabels}
              onInspect={onInspectReceipt}
            />{" "}
            views or &lt;{" "}
            <NumberWithReceipt
              display={`${alloc.falsifier.eng_pct_threshold.toFixed(1)}%`}
              receipt={alloc.receipts.falsifier_eng}
              highlightLabels={highlightLabels}
              onInspect={onInspectReceipt}
            />{" "}
            eng. at 72h → freeze scale.
          </div>
        </div>
      </div>

      {/* 7. Evidence Receipt Footer */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-ink/10 pt-2.5 font-mono text-[10px] text-ink/55">
        <div className="flex flex-wrap items-center gap-2">
          <span>7. Evidence:</span>
          <span className="truncate max-w-[200px] text-ink/75">{alloc.evidence_receipt.source}</span>
          <span>·</span>
          <span>{alloc.evidence_receipt.model_version}</span>
          <span>·</span>
          <DataOriginBadge label={alloc.evidence_receipt.label} prominent={highlightLabels} />
        </div>
        {onChallenge && !dropped && (
          <button
            type="button"
            onClick={() => onChallenge(alloc.creator_id)}
            className="rounded border border-ink/20 px-2 py-0.5 text-[10px] uppercase tracking-wider text-ink/80 transition hover:border-cobalt hover:text-cobalt"
          >
            Inspect / Compare →
          </button>
        )}
      </div>
    </motion.article>
  );
}
