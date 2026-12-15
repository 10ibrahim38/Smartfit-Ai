/** Static export: FastAPI serves the built files from apps/api/static/dashboard on the same Cloud Run URL. */
const nextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  // During `next dev`, forward API calls to a local uvicorn on port 8000.
  ...(process.env.NODE_ENV === "development" && {
    async rewrites() {
      return [{ source: "/v1/:path*", destination: "http://127.0.0.1:8000/v1/:path*" }];
    },
  }),
};
export default nextConfig;
