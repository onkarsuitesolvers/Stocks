/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  output: "standalone",
  async rewrites() {
    // Proxy API calls to the backend in development so the browser talks to a
    // single origin. Overridable via NEXT_PUBLIC_API_BASE_URL in production.
    const apiBase = process.env.API_PROXY_TARGET || "http://localhost:8000";
    return [
      {
        source: "/api/:path*",
        destination: `${apiBase}/api/:path*`,
      },
      // The backend also serves system endpoints at the root (not under /api):
      // /version, /healthz, /readyz, /metrics. The dashboard's BackendStatus
      // calls /version, so proxy these through too or it 404s at the frontend.
      { source: "/version", destination: `${apiBase}/version` },
      { source: "/healthz", destination: `${apiBase}/healthz` },
      { source: "/readyz", destination: `${apiBase}/readyz` },
      { source: "/metrics", destination: `${apiBase}/metrics` },
    ];
  },
};

module.exports = nextConfig;
