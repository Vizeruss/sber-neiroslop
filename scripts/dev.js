const { spawn, spawnSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const windows = process.platform === "win32";
const pythonInVenv = path.join(
  root,
  ".venv",
  windows ? "Scripts" : "bin",
  windows ? "python.exe" : "python"
);
const python = process.env.PYTHON || "python";

function run(command, args) {
  const result = spawnSync(command, args, { cwd: root, stdio: "inherit" });
  if (result.error) {
    console.error(`Could not run ${command}: ${result.error.message}`);
    process.exit(1);
  }
  if (result.status !== 0) {
    process.exit(result.status || 1);
  }
}

if (!fs.existsSync(pythonInVenv)) {
  run(python, ["-m", "venv", ".venv"]);
}

run(pythonInVenv, ["-m", "pip", "install", "-r", "requirements.txt"]);

let vite;
try {
  const viteEntry = require.resolve("vite", { paths: [root] });
  vite = path.resolve(path.dirname(viteEntry), "..", "..", "bin", "vite.js");
} catch (error) {
  if (error.code !== "MODULE_NOT_FOUND") throw error;
  console.error("Vite is missing. Run npm install and try again.");
  process.exit(1);
}
if (!fs.existsSync(vite)) {
  console.error("Vite is missing. Run npm install and try again.");
  process.exit(1);
}

console.log("React UI: http://127.0.0.1:5173");
console.log("FastAPI:  http://127.0.0.1:8000");

const children = [
  spawn(
  pythonInVenv,
  [
    "-m",
    "uvicorn",
    "api:app",
    "--reload",
    "--host",
    "127.0.0.1",
    "--port",
    "8000",
  ],
  { cwd: root, stdio: "inherit" }
  ),
  spawn(process.execPath, [vite, "--config", path.join(root, "vite.config.js")], {
    cwd: root,
    stdio: "inherit",
  }),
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
