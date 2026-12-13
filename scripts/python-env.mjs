import { existsSync } from "node:fs";
import path from "node:path";

export function pythonExecutable(root) {
  const windows = process.platform === "win32";
  const venv = path.join(
    root,
    ".venv",
    windows ? "Scripts" : "bin",
    windows ? "python.exe" : "python"
  );
  return existsSync(venv) ? venv : process.env.PYTHON || "python";
}
