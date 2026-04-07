module.exports = {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Noto Serif SC"', 'Georgia', 'serif'],
        display: ['"Ma Shan Zheng"', 'cursive'],
      },
      colors: {
        ink: {
          DEFAULT: '#2c2824',
          muted: '#6b6459',
          light: '#8a8275',
        },
        paper: {
          DEFAULT: '#f2ebe0',
          deep: '#e6dcc8',
          dim: '#ddd2c2',
        },
        seal: {
          DEFAULT: '#b63d32',
          dark: '#8f2e26',
        },
        jade: {
          DEFAULT: '#2d5a4a',
          light: '#3d7a64',
        },
        felt: {
          DEFAULT: '#131a16',
          panel: '#1a2420',
          lift: '#243028',
        },
        gold: {
          DEFAULT: '#c9a227',
          muted: '#9a8628',
          dim: '#5e5220',
        },
        cream: {
          DEFAULT: '#ebe6d8',
          muted: '#a09888',
        },
      },
      boxShadow: {
        scroll: '0 2px 12px rgba(44, 40, 36, 0.08), 0 1px 0 rgba(255,255,255,0.6) inset',
        'felt-inset': 'inset 0 1px 0 rgba(255,255,255,0.05)',
        card: '0 14px 40px rgba(0,0,0,0.4), 0 0 0 1px rgba(201,162,39,0.14)',
      },
    },
  },
  plugins: [],
}
