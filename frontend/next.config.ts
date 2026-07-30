import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // FinAlly is a static export served by the FastAPI backend as a single
  // origin at http://localhost:8000 — no Next.js server, no API routes here.
  output: "export",
  images: {
    // next/image's default loader needs a running server; static export
    // requires unoptimized (plain <img>) images.
    unoptimized: true,
  },
  turbopack: {
    // Silence the workspace-root inference warning — a lockfile exists
    // above this repo checkout on this machine, but frontend/ is its own
    // self-contained project (PLAN.md §4).
    root: __dirname,
  },
};

export default nextConfig;
