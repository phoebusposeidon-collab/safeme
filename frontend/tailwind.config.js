/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        safeme: {
          primary: "#0e7490",
          secondary: "#0891b2",
          accent: "#f59e0b",
          danger: "#dc2626",
          success: "#16a34a",
          warning: "#ea580c",
        }
      }
    },
  },
  plugins: [],
}
