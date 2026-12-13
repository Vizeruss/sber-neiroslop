const path = require("node:path");

module.exports = {
  root: __dirname,
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/analytics": "http://127.0.0.1:8000",
      "/voice": { target: "http://127.0.0.1:8000", ws: true },
      "/ask": "http://127.0.0.1:8000",
      "/candidates": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000",
      "/meta": "http://127.0.0.1:8000",
      "/overview": "http://127.0.0.1:8000",
      "/prod": "http://127.0.0.1:8000",
      "/usage": "http://127.0.0.1:8000",
      "/reports": "http://127.0.0.1:8000",
      "/favorites": "http://127.0.0.1:8000",
      "/profile": "http://127.0.0.1:8000",
      "/refresh": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: path.resolve(__dirname, "dist"),
    emptyOutDir: true,
  },
};
