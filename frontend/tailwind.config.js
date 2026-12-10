/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f5f7ff',
          100: '#ebefff',
          500: '#5b5cf0',
          600: '#4a43e0',
          700: '#3d35c7',
          900: '#1f1b63'
        },
        gold: '#f2b94b'
      },
      boxShadow: {
        glow: '0 10px 40px rgba(91,92,240,0.25)'
      }
    },
  },
  plugins: [],
}
