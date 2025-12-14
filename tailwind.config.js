/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './frontend/src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#15263b',
        ocean: '#126b70',
        sand: '#f5f2eb',
        coral: '#e88868',
      },
      boxShadow: { soft: '0 12px 40px rgba(21, 38, 59, 0.08)' },
    },
  },
  plugins: [],
}
