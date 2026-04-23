import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./hooks/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#050816",
        panel: "#0a1020",
        line: "#1f2a44",
        glow: "#52e5ff",
        accent: "#7c5cff",
        mint: "#49f2b1",
        warn: "#ffb457",
        danger: "#ff647c"
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(82, 229, 255, 0.16), 0 18px 60px rgba(10,16,32,0.45)"
      },
      backgroundImage: {
        noise:
          "radial-gradient(circle at top left, rgba(82,229,255,0.14), transparent 30%), radial-gradient(circle at bottom right, rgba(124,92,255,0.18), transparent 32%)"
      }
    }
  },
  plugins: []
};

export default config;
