import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        bg: {
          base: "#0a0a0f",
          card: "#13131c",
          subtle: "#1c1c28",
          border: "#262638",
        },
        accent: {
          bio: "#00d97e", // vert biotech
          plasma: "#8b5cf6", // violet plasma
          amber: "#f59e0b",
          coral: "#ef4444",
        },
        ink: {
          primary: "#e4e4e7",
          muted: "#a1a1aa",
          dim: "#71717a",
        },
      },
      fontFamily: {
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "sans-serif",
        ],
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "fade-in": "fadeIn 0.4s ease-out",
        "slide-up": "slideUp 0.5s ease-out",
        glow: "glow 2s ease-in-out infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { transform: "translateY(8px)", opacity: "0" },
          "100%": { transform: "translateY(0)", opacity: "1" },
        },
        glow: {
          "0%, 100%": { boxShadow: "0 0 14px rgba(0, 217, 126, 0.3)" },
          "50%": { boxShadow: "0 0 28px rgba(0, 217, 126, 0.55)" },
        },
      },
    },
  },
  plugins: [],
};

export default config;
