/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#070D1F',
          900: '#0B132B',
          800: '#1C2541',
          700: '#27345A',
        },
        teal: {
          400: '#2DD4BF',
          500: '#14B8A6',
          600: '#0D9488',
        },
        lime: {
          400: '#A3E635',
          500: '#84CC16',
        },
        cream: {
          50: '#FAF9F6',
          100: '#F3F1EA',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
