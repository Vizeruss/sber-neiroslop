import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { pythonExecutable } from "./python-env.mjs";

const require = createRequire(import.meta.url);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const backend = path.join(root, "backend");
const frontend = path.join(root, "frontend");
const python = pythonExecutable(root);

function run(command, args, cwd) {
  const result = spawnSync(command, args, { cwd, stdio: "inherit" });
  if (result.error) {
    console.error(`Could not run ${command}: ${result.error.message}`);
    process.exit(1);
  }
  if (result.status !== 0) {
    process.exit(result.status || 1);
  }
}

if (!existsSync(python)) {
  run(process.env.PYTHON || "python", ["-m", "venv", path.join(root, ".venv")], root);
}

run(python, ["-m", "pip", "install", "-r", path.join(backend, "requirements.txt")], root);

let vite;
try {
  const viteEntry = require.resolve("vite", { paths: [root, frontend] });
  vite = path.resolve(path.dirname(viteEntry), "..", "..", "bin", "vite.js");
} catch (error) {
  if (error.code !== "MODULE_NOT_FOUND") throw error;
  console.error("Vite is missing. Run npm install and try again.");
  process.exit(1);
}
if (!existsSync(vite)) {
  console.error("Vite is missing. Run npm install and try again.");
  process.exit(1);
}

console.log("React UI: http://127.0.0.1:5173");
console.log("FastAPI:  http://127.0.0.1:8000");

const children = [
  spawn(python, ["-m", "uvicorn", "app.main:app", "--reload"], {
    cwd: backend,
    stdio: "inherit",
  }),
  spawn(process.execPath, [vite], { cwd: frontend, stdio: "inherit" }),
];

let stopping = false;

function stop(code) {
  if (stopping) return;
  stopping = true;
  process.exitCode = code;
  for (const child of children) {
    if (child.exitCode === null && !child.killed) child.kill();
  }
}

for (const child of children) {
  child.on("error", (error) => {
    console.error(`Could not start a development process: ${error.message}`);
    stop(1);
  });
  child.on("exit", (code, signal) => {
    if (!stopping) {
      stop(signal ? 1 : code || 0);
    }
  });
}

process.once("SIGINT", () => stop(130));
process.once("SIGTERM", () => stop(143));
