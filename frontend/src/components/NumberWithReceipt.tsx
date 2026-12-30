"use client";

import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { FileCheck2, ShieldCheck, X } from "lucide-react";
import { ProvenanceReceipt } from "@/lib/types";
import { formatCompact } from "@/lib/api";

interface Props {
  display: string;
  receipt?: ProvenanceReceipt;
  highlightLabels?: boolean;
  className?: string;
  darkSurface?: boolean;
  onInspect?: (receipt: ProvenanceReceipt) => void;
}

export function DataOriginBadge({
  label,
  prominent = false,
}: {
  label: "REAL" | "SIM";
  prominent?: boolean;
}) {
  const isSim = label === "SIM";
  return (
    <span
      className={`inline-flex items-center rounded px-1.5 py-[1px] font-mono text-[9px] font-semibold uppercase tracking-[0.1em] transition-all ${
        isSim
          ? prominent
            ? "border border-verify/70 bg-verify/20 text-verify ring-2 ring-verify/30"
            : "border border-ink/20 bg-manila/90 text-ink/75"
          : prominent
          ? "border border-trusted/70 bg-trusted/20 text-trusted ring-2 ring-trusted/30"
          : "border border-trusted/30 bg-trusted/10 text-trusted"
      }`}
    >
      {label}
    </span>
  );
}

export function NumberWithReceipt({
  display,
  receipt,
  highlightLabels = false,
  className = "",
  darkSurface = false,
  onInspect,
}: Props) {
  const [open, setOpen] = useState(false);

  if (!receipt) {
    return <span className={`tabular-nums ${className}`}>{display}</span>;
  }

  return (
    <span className="relative inline-flex items-center gap-1 align-baseline">
      <button
        type="button"
        onClick={() => {
          setOpen((v) => !v);
          onInspect?.(receipt);
        }}
        title="Click for NumberGateway Provenance Receipt"
        className={`group inline-flex items-center gap-1 rounded px-0.5 tabular-nums transition-all hover:ring-1 hover:ring-cobalt/60 focus:outline-none ${
          darkSurface ? "hover:bg-white/10" : "hover:bg-cobalt/10"
        } ${className}`}
      >
        <span>{display}</span>
        <FileCheck2
          className={`h-3 w-3 shrink-0 opacity-45 transition-opacity group-hover:opacity-100 ${
            darkSurface ? "text-cobaltglow" : "text-cobalt"
          }`}
        />
      </button>

      {highlightLabels && <DataOriginBadge label={receipt.label} prominent />}

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 6, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 4, scale: 0.96 }}
            transition={{ type: "spring", stiffness: 280, damping: 24 }}
            className="fixed sm:absolute left-4 right-4 sm:left-0 sm:right-auto top-auto sm:top-full z-50 mt-2 w-auto sm:w-80 rounded-lg border border-white/20 bg-obsidian/95 p-3.5 text-left text-gallery shadow-2xl backdrop-blur-xl"
          >
            <div className="flex items-center justify-between border-b border-white/10 pb-2">
              <div className="flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-cobaltglow" />
                <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-white/75">
                  NumberGateway Receipt
                </span>
              </div>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setOpen(false);
                }}
                className="rounded p-0.5 text-white/50 hover:bg-white/10 hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="mt-2.5 grid grid-cols-2 gap-x-3 gap-y-1.5 font-mono text-[11px]">
              <div>
                <div className="text-[9px] uppercase tracking-wider text-white/45">Value</div>
                <div className="font-semibold text-white tabular-nums">{receipt.formatted}</div>
              </div>
              <div>
                <div className="text-[9px] uppercase tracking-wider text-white/45">Origin</div>
                <div className="flex items-center gap-1.5">
                  <span className="uppercase text-cobaltglow">{receipt.source}</span>
                  <DataOriginBadge label={receipt.label} prominent />
                </div>
              </div>
              <div>
                <div className="text-[9px] uppercase tracking-wider text-white/45">Model / Engine</div>
                <div className="truncate text-white/85">{receipt.model_version}</div>
              </div>
              <div>
                <div className="text-[9px] uppercase tracking-wider text-white/45">Unit</div>
                <div className="text-white/85">{receipt.unit}</div>
              </div>
              {receipt.confidence_interval && receipt.confidence_interval.length >= 2 && (
                <div className="col-span-2">
                  <div className="text-[9px] uppercase tracking-wider text-white/45">80% Interval</div>
                  <div className="text-white/90 tabular-nums">
                    [{formatCompact(receipt.confidence_interval[0])} —{" "}
                    {formatCompact(receipt.confidence_interval[receipt.confidence_interval.length - 1])}]
                  </div>
                </div>
              )}
              {receipt.note && (
                <div className="col-span-2 border-t border-white/10 pt-1.5 font-sans text-[11px] leading-snug text-white/70">
                  {receipt.note}
                </div>
              )}
            </div>

            {/* Micro-barcode & timestamp */}
            <div className="mt-2.5 flex items-center justify-between border-t border-white/10 pt-2">
              <div className="flex h-3 items-end gap-[1.5px] opacity-60" aria-hidden>
                {Array.from({ length: 22 }).map((_, i) => (
                  <span
                    key={i}
                    className="bg-white"
                    style={{
                      width: i % 3 === 0 ? "2px" : "1px",
                      height: `${6 + ((i * 7 + receipt.id.length) % 7)}px`,
                    }}
                  />
                ))}
              </div>
              <span className="font-mono text-[9px] text-white/45">{receipt.timestamp}</span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </span>
  );
}
