import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { pythonExecutable } from "./python-env.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const result = spawnSync(
  pythonExecutable(root),
  ["-m", "unittest", "discover", "-s", "tests", "-v"],
  { cwd: path.join(root, "backend"), stdio: "inherit" }
);

process.exit(result.status ?? 1);
