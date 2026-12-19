import { defineConfig } from 'astro/config';
import react from '@astrojs/react';

// Sitio estático: `npm run build` genera /dist, listo para Netlify, Vercel, Cloudflare Pages o cualquier hosting.
export default defineConfig({
  integrations: [react()],
  
});
