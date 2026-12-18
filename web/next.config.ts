import type { NextConfig } from "next";
import path from "node:path";
const dev = process.env.NODE_ENV === "development";
const config: NextConfig = {
  turbopack: { root: path.resolve(process.cwd(), "..") },
  ...(dev
    ? {
        async rewrites() {
          return [
            "/health",
            "/farms",
            "/farms/:id",
            "/replay",
            "/replay/run",
          ].map((source) => ({
            source,
            destination: "http://127.0.0.1:8371" + source,
          }));
        },
      }
    : { output: "export" as const }),
};
export default config;
