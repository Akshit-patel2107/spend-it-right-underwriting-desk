"use client";

import React from "react";
import { motion } from "framer-motion";
import { CreatorAllocation } from "@/lib/types";

interface Props {
  allocations: CreatorAllocation[];
  allCandidates?: any[];
  highlightedId?: string | null;
  onSelectCreator?: (creatorId: string) => void;
}

export function OrbitalVisualizer({
  allocations,
  allCandidates = [],
  highlightedId,
  onSelectCreator,
}: Props) {
  const selectedIds = new Set(allocations.map((a) => a.creator_id));

  // Plot up to 14 candidate creators along concentric risk/return orbits
  const pool = allCandidates.length > 0 ? allCandidates.slice(0, 14) : allocations;

  return (
    <div className="relative overflow-hidden rounded-xl border border-ink/15 bg-obsidian p-4 text-gallery shadow-lg">
      <div className="flex items-center justify-between border-b border-white/10 pb-2.5">
        <div>
          <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-white/55">
            Orbital Precision Field
          </div>
          <div className="font-serif text-base italic text-white/95">
            Risk-Return Trajectory Orbits
          </div>
        </div>
        <span className="rounded border border-cobaltglow/40 bg-cobalt/15 px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider text-cobaltglow">
          {allocations.length} Funded
        </span>
      </div>

      <div className="relative mx-auto mt-2 aspect-square max-w-[260px]">
        <svg viewBox="0 0 260 260" className="h-full w-full overflow-visible">
          {/* Concentric 1px technical orbits */}
          {[42, 74, 106].map((r, idx) => (
            <motion.circle
              key={r}
              cx="130"
              cy="130"
              r={r}
              fill="none"
              stroke={idx === 1 ? "rgba(47,111,237,0.38)" : "rgba(255,255,255,0.14)"}
              strokeWidth="1"
              strokeDasharray={idx === 2 ? "3 4" : undefined}
              initial={{ scale: 0.88, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.8, delay: idx * 0.12 }}
            />
          ))}

          {/* Crosshair registration lines */}
          <line x1="130" y1="10" x2="130" y2="250" stroke="rgba(255,255,255,0.08)" strokeWidth="1" />
          <line x1="10" y1="130" x2="250" y2="130" stroke="rgba(255,255,255,0.08)" strokeWidth="1" />

          {/* Center Campaign Gravity Core */}
          <circle cx="130" cy="130" r="6" fill="#2F6FED" />
          <circle cx="130" cy="130" r="11" fill="none" stroke="#4F8CFF" strokeWidth="0.8" opacity="0.7" />
          <text
            x="130"
            y="149"
            textAnchor="middle"
            className="fill-white/55 font-mono text-[7px] uppercase tracking-[0.14em]"
          >
            CAMPAIGN CORE
          </text>

          {/* Creator orbital nodes */}
          {pool.map((c: any, idx: number) => {
            const cid = c.creator_id;
            const isSel = selectedIds.has(cid);
            const isHi = highlightedId === cid;
            const grade = c.audit_grade || c.audit?.audit_grade || "TRUSTED";

            // Orbit radius mapped by audit risk: TRUSTED inner/mid, VERIFY mid/outer, HIGH RISK outer
            const radius =
              grade === "TRUSTED"
                ? isSel
                  ? 46 + (idx % 3) * 8
                  : 74 + (idx % 2) * 10
                : grade === "VERIFY"
                ? 88
                : 108;

            const angle = ((idx * 137.5) % 360) * (Math.PI / 180);
            const x = 130 + radius * Math.cos(angle);
            const y = 130 + radius * Math.sin(angle);

            const fill = isHi
              ? "#C83E2B"
              : isSel
              ? "#4F8CFF"
              : grade === "HIGH RISK"
              ? "#B8323C"
              : "rgba(255,255,255,0.35)";

            return (
              <g
                key={cid}
                className="cursor-pointer"
                onClick={() => onSelectCreator?.(cid)}
              >
                {isSel && (
                  <motion.line
                    x1="130"
                    y1="130"
                    x2={x}
                    y2={y}
                    stroke="rgba(79,140,255,0.38)"
                    strokeWidth="0.9"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.5, delay: 0.2 + idx * 0.05 }}
                  />
                )}
                <motion.circle
                  cx={x}
                  cy={y}
                  r={isSel || isHi ? 5.5 : 3.5}
                  fill={fill}
                  stroke={isSel || isHi ? "#FFFFFF" : "none"}
                  strokeWidth="1.2"
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: "spring", stiffness: 220, damping: 18, delay: idx * 0.03 }}
                />
                {(isSel || isHi) && (
                  <text
                    x={x}
                    y={y - 8}
                    textAnchor="middle"
                    className="fill-white font-mono text-[8px] font-semibold"
                  >
                    {cid}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-2.5 font-mono text-[9px] text-white/60">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-cobaltglow" /> Selected Pilot/Scale
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-vermilion" /> Challenged
        </span>
        <span>Inner = Lower Audit Risk</span>
      </div>
    </div>
  );
}
