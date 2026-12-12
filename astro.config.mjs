// @ts-check
import { defineConfig } from 'astro/config';
import yaml from '@rollup/plugin-yaml';
import { creativeDevPlugin } from './src/utils/creative-dev-server.js';

// https://astro.build/config
export default defineConfig({
  site: 'https://aatualatalo.com',
  prefetch: {
    defaultStrategy: 'hover'
  },
  server: {
    host: true
  },
  devToolbar: { enabled: false },
  vite: {
    // Keep traditional media queries in the minified stylesheet for older phones.
    build: { cssTarget: ['chrome90', 'safari14'] },
    plugins: [yaml(), creativeDevPlugin()]
  }
});
