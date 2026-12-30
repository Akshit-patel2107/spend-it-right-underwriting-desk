import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        obsidian: "#08080A",
        deepviolet: "#1A0B2E",
        royalviolet: "#2B1055",
        gallery: "#F4F2ED",
        manila: "#EAE3D2",
        vellum: "#F7F3E8",
        hairline: "#D6CFC2",
        ink: "#111114",
        secondaryink: "#57534E",
        vermilion: "#C83E2B",
        cobalt: "#2F6FED",
        cobaltglow: "#4F8CFF",
        trusted: "#1F8A5B",
        verify: "#C47F1A",
        highrisk: "#B8323C",
      },
      fontFamily: {
        serif: ["var(--font-instrument-serif)", "Georgia", "serif"],
        impact: ["var(--font-archivo-black)", "sans-serif"],
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        mono: ["var(--font-jetbrains-mono)", "monospace"],
      },
    },
  },
  plugins: [],
};
export default config;
