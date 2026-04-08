import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  transpilePackages: ["@looklib/ui"],
  experimental: {
    typedRoutes: true,
  },
  images: {
    remotePatterns: [],
  },
};

export default nextConfig;
