const backend = new URL(process.env.API_INTERNAL || "http://127.0.0.1:8000")
if (!["localhost", "127.0.0.1", "[::1]", "api"].includes(backend.hostname)
    || !["http:", "https:"].includes(backend.protocol) || backend.username || backend.password
    || backend.pathname !== "/" || backend.search || backend.hash) {
  throw new Error("API_INTERNAL deve indicare un backend locale")
}

export default {
  devIndicators: false,
  poweredByHeader: false,
  async rewrites() {
    return [{source:"/api/v1/:path*",destination:backend.origin+"/api/v1/:path*"}]
  }
}
