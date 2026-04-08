/** @type {import('next').NextConfig} */
const nextConfig = {
  transpilePackages: ["@looklib/ui", "@looklib/contracts", "@looklib/test-utils"],
  output: "standalone",
};

export default nextConfig;
