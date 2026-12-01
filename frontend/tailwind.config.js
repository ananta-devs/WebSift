/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          bg: '#0B1220',
          surface: '#111B2E',
          elevated: '#18243A',
          primary: '#60A5FA',
          accent: '#2DD4BF',
          text: '#F1F5F9',
          muted: '#94A3B8',
          border: '#263449',
        },
        light: {
          bg: '#F8FAFC',
          surface: '#FFFFFF',
          elevated: '#F1F5F9',
          primary: '#2563EB',
          accent: '#0D9488',
          text: '#0F172A',
          muted: '#64748B',
          border: '#E2E8F0',
        }
      },
    },
  },
  plugins: [],
}
