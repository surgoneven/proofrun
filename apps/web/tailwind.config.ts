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
        "bg-base": "var(--color-bg-base, #0a0a0f)",
        "bg-surface": "var(--color-bg-surface, #13131a)",
        "bg-elevated": "var(--color-bg-elevated, #1c1c26)",
        "accent-teal": "var(--color-accent-teal, #00d4b4)",
        "accent-amber": "var(--color-accent-amber, #f59e0b)",
        "accent-red": "var(--color-accent-red, #ef4444)",
        "accent-green": "var(--color-accent-green, #22c55e)",
        "text-primary": "var(--color-text-primary, #f8fafc)",
        "text-secondary": "var(--color-text-secondary, #94a3b8)",
        "text-muted": "var(--color-text-muted, #475569)",
        "border-subtle": "var(--color-border-subtle, #1e293b)",
        "seal-gold": "var(--color-seal-gold, #c9a227)",
        "paper-bg": "var(--color-paper-bg, #faf6ef)",
        "paper-text": "var(--color-paper-text, #1a1a1a)",
      },
      fontFamily: {
        display: ["var(--font-display)", "Playfair Display", "Georgia", "serif"],
        mono: ["var(--font-mono)", "JetBrains Mono", "monospace"],
        sans: ["var(--font-sans)", "Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
