import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { pythonExecutable } from "./python-env.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const backend = path.join(root, "backend");
const integration = path.join(root, "tests", "integration");
const python = pythonExecutable(root);

const result = spawnSync(
  python,
  ["-m", "unittest", "discover", "-s", integration, "-t", integration, "-v"],
  {
    cwd: root,
    stdio: "inherit",
    env: { ...process.env, PYTHONPATH: backend },
  }
);

process.exit(result.status ?? 1);

