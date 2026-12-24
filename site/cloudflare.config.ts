import { defineConfig } from "cf/config";

// The site is static: an assets-only Worker serving the Astro build.
// Deploy with `npm run deploy` (builds, then `cf deploy ./dist`).
export default defineConfig({
  worker: {
    name: "geist-meow",
    compatibilityDate: "2026-11-26",
    // Cloudflare creates the DNS record and certificate on deploy.
    domains: ["geist-meow.dhrv.pw"],
    workersDev: false,
    previewUrls: false,
    assets: {
      // Unknown paths get dist/404.html with a 404 status.
      notFoundHandling: "404-page",
    },
  },
});
