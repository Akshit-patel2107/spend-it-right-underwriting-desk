import type { Transition } from "framer-motion";

/**
 * Spend It Right — Motion Brand Language Presets
 * Weighted, tactile, physical paper & steel choreography (zero gratuitous bounce).
 */
export const SPRING_TACTILE: Transition = {
  type: "spring",
  stiffness: 140,
  damping: 22,
  mass: 1.1,
};

export const SPRING_SNAP: Transition = {
  type: "spring",
  stiffness: 280,
  damping: 24,
};

export const MOTION_TIMINGS = {
  dossierAssemblyMs: 520,
  orbitalDrawMs: 800,
  cardStaggerSec: 0.08,
  budgetCompressionSec: 0.48,
  stampImpactSec: 0.26,
} as const;
