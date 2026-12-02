/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#07090E',
        surface: {
          DEFAULT: '#0D111A',
          hover: '#131926',
          border: 'rgba(255, 255, 255, 0.08)',
        },
        neon: {
          cyan: '#00F0FF',
          violet: '#A855F7',
          emerald: '#00FFA3',
          amber: '#FFB800',
          rose: '#FF3366',
        },
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'glow-cyan': '0 0 25px rgba(0, 240, 255, 0.35)',
        'glow-violet': '0 0 25px rgba(168, 85, 247, 0.35)',
        'glow-emerald': '0 0 25px rgba(0, 255, 163, 0.35)',
        'glow-amber': '0 0 25px rgba(255, 184, 0, 0.35)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'spin-slow': 'spin 12s linear infinite',
      },
    },
  },
  plugins: [],
}
