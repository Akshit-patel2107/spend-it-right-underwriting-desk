"use client";

import React from "react";

/**
 * Monochrome 8K Editorial Category Plate (no faces, no names, no cartoon vectors).
 * Renders tactile studio light / glass refraction / architectural stone macro textures.
 */
export function CreatorCategoryPlate({
  creatorId,
  contentType,
  archetype,
}: {
  creatorId: string;
  contentType: string;
  archetype: string;
}) {
  const seed = creatorId.split("").reduce((acc, ch) => acc + ch.charCodeAt(0), 0);
  const angle = 115 + (seed % 50);
  const ringX = 28 + (seed % 44);
  const ringY = 25 + ((seed * 3) % 45);

  return (
    <div
      className="relative h-14 w-14 shrink-0 overflow-hidden rounded-md border border-ink/15 bg-obsidian shadow-inner"
      title={`${creatorId} · ${archetype} (Anonymized Editorial Plate)`}
    >
      {/* Monochrome studio light gradient */}
      <div
        className="absolute inset-0"
        style={{
          background: `linear-gradient(${angle}deg, #0b0b0e 0%, #2a2a31 42%, #8e8d94 64%, #151519 100%)`,
        }}
      />
      {/* Frosted optical lens refraction */}
      <div
        className="absolute h-10 w-10 rounded-full border border-white/25 backdrop-blur-[1px]"
        style={{
          left: `${ringX}%`,
          top: `${ringY}%`,
          transform: "translate(-50%, -50%)",
          background:
            "radial-gradient(circle at 35% 35%, rgba(255,255,255,0.42), rgba(255,255,255,0.03) 65%, transparent)",
        }}
      />
      {/* Fine registration crosshair */}
      <svg className="absolute inset-0 h-full w-full opacity-35" viewBox="0 0 56 56">
        <line x1="28" y1="0" x2="28" y2="56" stroke="#ffffff" strokeWidth="0.4" strokeDasharray="2 3" />
        <line x1="0" y1="28" x2="56" y2="28" stroke="#ffffff" strokeWidth="0.4" strokeDasharray="2 3" />
        <circle cx="28" cy="28" r="18" fill="none" stroke="#ffffff" strokeWidth="0.5" />
      </svg>
      <div className="absolute bottom-1 left-1 right-1 flex items-center justify-between px-0.5 font-mono text-[7px] uppercase tracking-wider text-white/85">
        <span>{creatorId}</span>
        <span className="opacity-70">{contentType.slice(0, 3)}</span>
      </div>
    </div>
  );
}
