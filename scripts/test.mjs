import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { pythonExecutable } from "./python-env.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const backend = path.join(root, "backend");
const python = pythonExecutable(root);

// Старый структурированный путь работает с hr.db, которую пересоздаёт build.py.
// В чистом клоне её нет, поэтому тесты сами собирают базу.
if (!existsSync(path.join(backend, "data", "hr.db"))) {
  const build = spawnSync(
    python,
    [path.join(backend, "data", "build.py")],
    { cwd: backend, stdio: "inherit" }
  );
  if (build.status !== 0) {
    process.exit(build.status ?? 1);
  }
}

const result = spawnSync(
  python,
  ["-m", "unittest", "discover", "-s", "tests", "-v"],
  { cwd: backend, stdio: "inherit" }
);

process.exit(result.status ?? 1);
