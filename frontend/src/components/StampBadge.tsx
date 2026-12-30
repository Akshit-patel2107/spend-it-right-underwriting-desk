"use client";

import React from "react";

export type StampVariant =
  | "pilot-locked"
  | "staged-ready"
  | "verify-scale"
  | "falsifier-armed"
  | "dropped"
  | "classified";

const STAMP_MAP: Record<StampVariant, { label: string; style: string; tilt: string }> = {
  "pilot-locked": {
    label: "UNDERWRITTEN · PILOT LOCKED",
    style: "border-vermilion text-vermilion",
    tilt: "-rotate-3",
  },
  "staged-ready": {
    label: "STAGED · READY FOR LOCK",
    style: "border-cobalt text-cobalt",
    tilt: "-rotate-2",
  },
  "verify-scale": {
    label: "VERIFY BEFORE SCALE",
    style: "border-verify text-verify",
    tilt: "-rotate-2",
  },
  "falsifier-armed": {
    label: "FALSIFIER ARMED",
    style: "border-ink/70 text-ink/80",
    tilt: "rotate-1",
  },
  dropped: {
    label: "DROPPED · COUNTERFACTUAL",
    style: "border-vermilion/65 text-vermilion/75",
    tilt: "-rotate-6",
  },
  classified: {
    label: "CLASSIFIED · LIVE2.AI INTELLIGENCE",
    style: "border-ink/35 text-ink/50",
    tilt: "-rotate-1",
  },
};

export function StampBadge({
  variant,
  customLabel,
  className = "",
}: {
  variant: StampVariant;
  customLabel?: string;
  className?: string;
}) {
  const cfg = STAMP_MAP[variant];
  return (
    <span
      className={`rubber-stamp inline-block rounded px-2.5 py-0.5 font-mono text-[9.5px] font-bold ${cfg.style} ${cfg.tilt} ${className}`}
    >
      {customLabel || cfg.label}
    </span>
  );
}
