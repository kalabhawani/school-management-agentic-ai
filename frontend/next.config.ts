import path from "node:path";
import type { NextConfig } from "next";

const frontendRoot = process.cwd();

const nextConfig: NextConfig = {
  /* config options here */
  output: "standalone",
  outputFileTracingRoot: frontendRoot,
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    root: frontendRoot,
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
