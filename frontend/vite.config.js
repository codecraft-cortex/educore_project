import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      // Pas d'injection SW hors build de prod (évite page sombre en local)
      injectRegister: process.env.NODE_ENV === 'production' ? 'auto' : false,
      devOptions: {
        enabled: false,
      },
      includeAssets: [
        'favicon.ico',
        'favicon.png',
        'favicon-32x32.png',
        'apple-touch-icon.png',
        'pwa-192.png',
        'pwa-512.png',
        'pwa-192-maskable.png',
        'pwa-512-maskable.png',
      ],
      manifest: {
        name: 'EduCore Excellence',
        short_name: 'EduCore',
        description: 'Gestion scolaire — disponible hors ligne',
        theme_color: '#0d3ba0',
        background_color: '#0d3ba0',
        display: 'standalone',
        start_url: '/login',
        scope: '/',
        lang: 'fr',
        icons: [
          {
            src: '/pwa-192.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'any',
          },
          {
            src: '/pwa-512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any',
          },
          {
            src: '/pwa-192-maskable.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'maskable',
          },
          {
            src: '/pwa-512-maskable.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
      },
      workbox: {
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/api\//, /^\/admin\//],
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2,webp}'],
        runtimeCaching: [
          {
            // Ne plus CacheFirst : un SW périmé servait JS/CSS morts → page sombre vide
            urlPattern: ({ request }) => request.destination === 'style'
              || request.destination === 'script'
              || request.destination === 'worker'
              || request.destination === 'font',
            handler: 'NetworkFirst',
            options: {
              cacheName: 'educore-static-assets',
              networkTimeoutSeconds: 4,
              expiration: {
                maxEntries: 120,
                maxAgeSeconds: 60 * 60 * 24 * 7,
              },
            },
          },
          {
            urlPattern: ({ request }) => request.destination === 'image',
            handler: 'StaleWhileRevalidate',
            options: {
              cacheName: 'educore-images',
              expiration: {
                maxEntries: 80,
                maxAgeSeconds: 60 * 60 * 24 * 30,
              },
            },
          },
        ],
      },
    }),
  ],
  server: {
    proxy: {
      '/api': {
        target: process.env.VITE_DEV_API_PROXY || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      '/media': {
        target: process.env.VITE_DEV_API_PROXY || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    sourcemap: false,
    rollupOptions: {
      output: {
        // Vite 8 (rolldown) : la forme objet de manualChunks n'est plus
        // supportée — la forme fonction est équivalente.
        manualChunks(id) {
          if (/node_modules\/recharts(\/|\b)/.test(id)) return 'recharts';
          if (/node_modules\/framer-motion(\/|\b)/.test(id)) return 'motion';
          if (/node_modules\/lucide-react(\/|\b)/.test(id)) return 'icons';
          // Vendor core séparé : reste en cache navigateur entre les déploiements
          if (/node_modules\//.test(id)) return 'vendor';
        },
      },
    },
  },
  optimizeDeps: {
    include: ['recharts', 'framer-motion'],
  },
})
