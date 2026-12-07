import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  // Load env variables so we can read VITE_AUTH_PROVIDER at config time.
  // Prefix '' loads ALL env vars (not just VITE_* ones).
  const env = loadEnv(mode, process.cwd(), '');
  const isAuthentik = env.VITE_AUTH_PROVIDER === 'authentik';

  return {
    base: '/admin/',
    plugins: [react()],
    resolve: {
      alias: {
        '@': resolve(__dirname, 'src'),
        '@components': resolve(__dirname, 'src/components'),
        '@pages': resolve(__dirname, 'src/pages'),
        '@hooks': resolve(__dirname, 'src/hooks'),
        '@services': resolve(__dirname, 'src/services'),
        '@store': resolve(__dirname, 'src/store'),
        '@utils': resolve(__dirname, 'src/utils'),
        '@types': resolve(__dirname, 'src/types'),
        '@assets': resolve(__dirname, 'src/assets'),
        '@theme': resolve(__dirname, 'src/theme'),
        // In the Authentik build, replace the Auth0 SDK with a compatibility
        // shim that maps all useAuth0() / Auth0Provider calls to react-oidc-context.
        // This avoids modifying every existing component that calls useAuth0().
        ...(isAuthentik
          ? { '@auth0/auth0-react': resolve(__dirname, 'src/shims/auth0Shim') }
          : {}),
      },
    },
    server: {
      port: 3000,
      open: false,
      proxy: {
        // Proxy API requests to backend during development
        '/api': {
          target: 'http://localhost:8000',
          changeOrigin: true,
          secure: false,
        },
      },
    },
    build: {
      outDir: 'dist',
      sourcemap: true,
      // Reduce chunk size warnings
      chunkSizeWarningLimit: 1000,
      rollupOptions: {
        input: {
          main: resolve(__dirname, 'index.html'),
          // Registered as an OIDC redirect URI (see backend/docs/onprem/authentik_initial_setup.md).
          // Must be built as a real entry so its `oidc-client-ts` import gets bundled —
          // public/ files are copied verbatim and can't resolve bare module specifiers.
          'silent-renew': resolve(__dirname, 'silent-renew.html'),
        },
        output: {
          manualChunks: {
            // Split vendor chunks
            vendor: ['react', 'react-dom', 'react-router-dom'],
            mui: ['@mui/material', '@mui/icons-material'],
            redux: ['@reduxjs/toolkit', 'react-redux'],
          },
        },
      },
    },
  };
});
