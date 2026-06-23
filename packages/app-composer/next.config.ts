import { NextConfig } from "next";

const nextConfig = {
  eslint: { ignoreDuringBuilds: true },
  typescript: { ignoreBuildErrors: true },
  pageExtensions: ["ts", "tsx", "mdx"],
  
  // Performance optimizations
  reactStrictMode: false, // Disable to reduce double-renders in dev
  
  // Disable telemetry for faster startup
  experimental: {
    // Faster refresh in development
    optimizePackageImports: ['@radix-ui/react-icons', 'lucide-react', 'react-hot-toast'],

    // Allow larger multipart uploads through Next.js middleware/proxy.
    // Default is effectively ~10MB; PDFs can exceed that and get truncated.
    // UI allows up to 500MB for audio/video, so the proxy must allow it too.
    // Note: this is a per-request limit; we still validate per-file size in the UI.
    middlewareClientMaxBodySize: 550 * 1024 * 1024, // 550MB
  },
  
  // Webpack configuration for hot-reload and performance
  webpack: (config, { dev, isServer }) => {
    if (dev && !isServer) {
      // Hot-reload polling for Docker on Windows
      config.watchOptions = {
        poll: 1000, // Check for changes every second
        aggregateTimeout: 300, // Delay before rebuilding
        ignored: ['**/node_modules/**', '**/.next/**'],
      };
    }
    
    // Performance: Reduce unnecessary processing
    config.optimization = {
      ...config.optimization,
      moduleIds: 'deterministic',
    };
    
    return config;
  },
  
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          {
            key: "Strict-Transport-Security",
            value: "max-age=31536000; includeSubDomains; preload",
          },
          {
            key: "X-Frame-Options",
            value: "DENY",
          },
          {
            key: "X-Content-Type-Options",
            value: "nosniff",
          },
          {
            key: "Referrer-Policy",
            value: "strict-origin-when-cross-origin",
          },
        ],
      },
    ];
  },

  async rewrites() {
    return [
      {
        source: "/favicon.ico",
        destination: "/icon.svg",
      },
    ];
  },
} satisfies NextConfig;

export default nextConfig;
