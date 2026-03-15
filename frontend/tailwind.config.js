/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        coral:   { DEFAULT: '#E8705A', light: '#F2A896', dark: '#C45240' },
        cream:   { DEFAULT: '#FDF6F0', dark: '#F5E8DC' },
        slate:   { DEFAULT: '#2D3748', light: '#4A5568' },
        muted:   '#718096',
        surface: '#FFFFFF',
      },
      fontFamily: {
        display: ['"Playfair Display"', 'Georgia', 'serif'],
        body:    ['"DM Sans"', 'system-ui', 'sans-serif'],
        mono:    ['"JetBrains Mono"', 'monospace'],
      },
      boxShadow: {
        card:  '0 2px 16px rgba(45,55,72,0.08)',
        hover: '0 8px 32px rgba(45,55,72,0.14)',
        glow:  '0 0 24px rgba(232,112,90,0.25)',
      },
      borderRadius: {
        xl2: '1.25rem',
        xl3: '1.5rem',
      },
    },
  },
  plugins: [],
}
