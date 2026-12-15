/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        canvas: "#F7F8FA",
        brand: {
          teal: "#0D7A6E",
          "teal-hover": "#0B665C",
          mint: "#ECFDF5",
          "mint-border": "#A7F3D0",
          emerald: "#047857",
        },
      },
      boxShadow: {
        card: "0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)",
        "card-hover": "0 4px 12px rgba(13, 122, 110, 0.08), 0 1px 3px rgba(15, 23, 42, 0.05)",
      },
    },
  },
  plugins: [],
};
