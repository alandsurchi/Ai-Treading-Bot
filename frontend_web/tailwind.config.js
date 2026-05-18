module.exports = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./features/**/*.{ts,tsx}",
    "./hooks/**/*.{ts,tsx}",
    "./services/**/*.{ts,tsx}",
    "./stores/**/*.{ts,tsx}",
    "./types/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-sans)"],
        serif: ["var(--font-serif)"]
      },
      colors: {
        ink: "var(--color-ink)",
        paper: "var(--color-paper)",
        ember: "var(--color-ember)",
        teal: "var(--color-teal)",
        amber: "var(--color-amber)",
        night: "var(--color-night)",
        mist: "var(--color-mist)"
      }
    }
  },
  plugins: [require("tailwindcss-animate")]
};
