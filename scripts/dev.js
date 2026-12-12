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

const server = spawn(
  pythonInVenv,
  ["-m", "uvicorn", "api:app", "--reload"],
  { cwd: root, stdio: "inherit" }
);

server.on("error", (error) => {
  console.error(`Could not start the development server: ${error.message}`);
  process.exitCode = 1;
});

server.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exitCode = code || 0;
});
