/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "sans-serif"],
      },
      colors: {
        vinix: {
          navy: "#0B132B",
          slate: "#1C2541",
          gold: "#D4AF37",
          amber: "#F59E0B",
          light: "#F8FAFC",
        },
      },
    },
  },
  plugins: [],
};
