/**
 * Запуск проекта одной командой.
 *
 * Скрипт поднимает оба сервера — бэкенд (FastAPI, :8000) и фронтенд (Vite,
 * :5173) — и сам готовит окружение: создаёт `.venv`, ставит зависимости из
 * `backend/requirements.txt` и npm-пакеты, проверяет занятость портов, ждёт
 * готовности серверов и по умолчанию открывает браузер.
 *
 * Режимы:
 *   node scripts/dev.mjs              — Vite с hot reload, браузер открывается;
 *   node scripts/dev.mjs --no-browser — то же без открытия браузера.
 *
 * Windows-обёртка для двойного клика — start.bat в корне репозитория.
 */
import { spawn, spawnSync } from "node:child_process";
import {
  existsSync,
  readFileSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { createRequire } from "node:module";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const backendDir = path.join(root, "backend");
const frontendDir = path.join(root, "frontend");
const venvDir = path.join(root, ".venv");
const venvPython = path.join(
  venvDir,
  process.platform === "win32" ? "Scripts" : "bin",
  process.platform === "win32" ? "python.exe" : "python"
);
const requirements = path.join(backendDir, "requirements.txt");
const depsStamp = path.join(venvDir, ".requirements.stamp");
const envFile = path.join(backendDir, ".env");

const API_PORT = 8000;
const WEB_PORT = 5173;
const START_TIMEOUT_MS = 60_000;

// Модули, которые обязаны импортироваться, иначе окружение переустанавливаем.
const REQUIRED_MODULES = [
  "fastapi",
  "uvicorn",
  "dotenv",
  "httpx",
  "gigachat",
  "multipart",
  "psycopg",
];

const children = [];
let stopping = false;

function fail(message) {
  console.error(`\n[ошибка] ${message}`);
  process.exit(1);
}

function readBackendEnv() {
  if (!existsSync(envFile)) {
    return {};
  }
  const values = {};
  let text;
  try {
    text = readFileSync(envFile, "utf8");
  } catch {
    return values;
  }
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.replace(/^\uFEFF/, "").trim();
    if (!line || line.startsWith("#")) {
      continue;
    }
    const match = line.match(
      /^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$/
    );
    if (!match) {
      continue;
    }
    let value = match[2].trim();
    const quoted =
      (value.startsWith('"') && value.endsWith('"')) ||
      (value.startsWith("'") && value.endsWith("'"));
    if (quoted) {
      value = value.slice(1, -1);
    } else {
      value = value.replace(/\s+#.*$/, "").trim();
    }
    values[match[1]] = value;
  }
  return values;
}

function run(command, args, options = {}) {
  const result = spawnSync(command, args, {
    cwd: root,
    stdio: "inherit",
    ...options,
  });
  if (result.error) {
    console.error(`Не удалось запустить ${command}: ${result.error.message}`);
    return 1;
  }
  return result.status ?? 1;
}

function checkNode() {
  const major = Number(process.versions.node.split(".")[0]);
  if (major < 22) {
    fail(
      `нужен Node.js 22 или новее, сейчас ${process.versions.node}. ` +
        "Установите LTS-версию с https://nodejs.org/ и запустите скрипт снова."
    );
  }
}

function pythonVersion(python) {
  const result = spawnSync(
    python,
    ["-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
    { encoding: "utf8" }
  );
  if (result.error || result.status !== 0) {
    return null;
  }
  const [major, minor] = (result.stdout || "").trim().split(".").map(Number);
  return Number.isInteger(major) && Number.isInteger(minor)
    ? { major, minor }
    : null;
}

function supported(version) {
  return version.major > 3 || (version.major === 3 && version.minor >= 11);
}

function findBasePython() {
  for (const candidate of [process.env.PYTHON, "python", "py"]) {
    if (candidate && pythonVersion(candidate)) {
      return candidate;
    }
  }
  return null;
}

function ensurePython() {
  if (existsSync(venvDir)) {
    const version = existsSync(venvPython)
      ? pythonVersion(venvPython)
      : null;
    if (version && supported(version)) {
      return venvPython;
    }

    console.log("Виртуальное окружение .venv повреждено — пересоздаю…");
    try {
      rmSync(venvDir, { recursive: true, force: true });
    } catch (error) {
      fail(`не удалось удалить поврежденное .venv: ${error.message}`);
    }
    if (existsSync(venvDir)) {
      fail("не удалось удалить поврежденное .venv. Проверьте права доступа.");
    }
  }

  const base = findBasePython();
  if (!base) {
    fail(
      "Python не найден. Установите Python 3.12+ с https://www.python.org/downloads/ " +
        "(при установке включите «Add python.exe to PATH») и запустите скрипт снова."
    );
  }

  const version = pythonVersion(base);
  if (!supported(version)) {
    fail(
      `нужен Python 3.11 или новее (рекомендуется 3.12), найден ` +
        `${version.major}.${version.minor}.`
    );
  }

  console.log(`Создаю виртуальное окружение .venv (${base})…`);
  if (run(base, ["-m", "venv", venvDir]) !== 0 || !existsSync(venvPython)) {
    fail("не удалось создать .venv. Проверьте установку Python и вывод выше.");
  }
  return venvPython;
}

function pythonDepsOk(python) {
  const result = spawnSync(
    python,
    ["-c", `import ${REQUIRED_MODULES.join(", ")}`],
    { stdio: "ignore" }
  );
  return !result.error && result.status === 0;
}

function installPythonDeps(python) {
  const requirementsTime = statSync(requirements).mtimeMs;
  const installedTime = existsSync(depsStamp) ? statSync(depsStamp).mtimeMs : 0;
  const upToDate = existsSync(depsStamp) && installedTime >= requirementsTime;

  if (upToDate && pythonDepsOk(python)) {
    return;
  }

  if (!existsSync(depsStamp) && pythonDepsOk(python)) {
    // Окружение уже рабочее (например, .venv скопирован): сеть не нужна.
    writeFileSync(depsStamp, new Date().toISOString());
    return;
  }

  console.log("Устанавливаю Python-зависимости из backend/requirements.txt…");
  if (
    run(python, [
      "-m",
      "pip",
      "install",
      "--disable-pip-version-check",
      "-r",
      requirements,
    ]) !== 0
  ) {
    fail("pip не смог установить зависимости. Проверьте интернет и вывод выше.");
  }
  if (!pythonDepsOk(python)) {
    fail(
      "зависимости установлены, но не импортируются. Удалите .venv и запустите скрипт снова."
    );
  }
  writeFileSync(depsStamp, new Date().toISOString());
}

function viteBin() {
  try {
    const entry = require.resolve("vite", { paths: [root, frontendDir] });
    const bin = path.resolve(path.dirname(entry), "..", "..", "bin", "vite.js");
    return existsSync(bin) ? bin : null;
  } catch {
    return null;
  }
}

function runNpm(args) {
  if (process.platform === "win32") {
    // cmd /c нужен потому, что npm на Windows — это npm.cmd.
    return run(process.env.ComSpec || "cmd.exe", [
      "/d",
      "/s",
      "/c",
      "npm",
      ...args,
    ]);
  }
  return run("npm", args);
}

function ensureNpmDeps() {
  if (viteBin()) {
    return;
  }
  console.log("Устанавливаю npm-зависимости (npm install)…");
  if (runNpm(["install", "--no-audit", "--no-fund"]) !== 0 || !viteBin()) {
    fail("npm install не завершился успешно. Проверьте Node.js и интернет.");
  }
}

function portFree(port) {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.unref();
    server.once("error", () => resolve(false));
    server.listen({ host: "127.0.0.1", port }, () => {
      server.close(() => resolve(true));
    });
  });
}

function portOpen(port) {
  return new Promise((resolve) => {
    const socket = net.connect({ host: "127.0.0.1", port });
    const done = (value) => {
      socket.destroy();
      resolve(value);
    };
    socket.setTimeout(500);
    socket.once("connect", () => done(true));
    socket.once("timeout", () => done(false));
    socket.once("error", () => done(false));
  });
}

async function waitForPorts(ports, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (stopping) {
      return false;
    }
    const opened = await Promise.all(ports.map(portOpen));
    if (opened.every(Boolean)) {
      return true;
    }
    await new Promise((resolve) => setTimeout(resolve, 300));
  }
  return false;
}

function launch(name, command, args, options) {
  const child = spawn(command, args, { env: process.env, ...options });
  child.on("error", (error) => {
    console.error(`\nНе удалось запустить ${name}: ${error.message}`);
    stop(1);
  });
  child.on("exit", (code, signal) => {
    // Небольшая задержка, чтобы Ctrl+C успел выставить stopping и не
    // выглядел как аварийное завершение сервера.
    setTimeout(() => {
      if (stopping) {
        return;
      }
      console.error(
        `\n${name} завершился (${signal ?? exitCodeText(code)}). См. вывод выше.`
      );
      stop(1);
    }, 100);
  });
  children.push(child);
  return child;
}

function exitCodeText(code) {
  // На Windows код завершения приходит беззнаковым (например, 4294967295
  // вместо -1), поэтому приводим его к человеческому виду.
  const signed = typeof code === "number" && code > 0x7fffffff ? code - 0x100000000 : code;
  return `код ${signed}`;
}

function stop(code, message) {
  if (stopping) {
    return;
  }
  stopping = true;
  process.exitCode = code;
  if (message) {
    console.log(message);
  }
  for (const child of children) {
    if (child.exitCode !== null || child.signalCode !== null) {
      continue;
    }
    if (process.platform === "win32") {
      // taskkill /T добивает и дочерние процессы uvicorn --reload.
      spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], {
        stdio: "ignore",
        windowsHide: true,
      });
    } else {
      child.kill("SIGTERM");
    }
  }
  // Страховка, если какой-то процесс не закрылся и держит event loop.
  setTimeout(() => process.exit(code), 5000).unref();
}

function openBrowser(url) {
  const options = { stdio: "ignore", detached: true, windowsHide: true };
  let child;
  if (process.platform === "win32") {
    child = spawn(process.env.ComSpec || "cmd.exe", [
      "/d",
      "/s",
      "/c",
      "start",
      "",
      url,
    ], options);
  } else if (process.platform === "darwin") {
    child = spawn("open", [url], options);
  } else {
    child = spawn("xdg-open", [url], options);
  }
  child.on("error", () => {});
  child.unref();
}

function printHelp() {
  console.log(`Запуск проекта: бэкенд :${API_PORT} + фронтенд :${WEB_PORT}.

Windows:      start.bat (двойной клик)
Без Windows:  npm run dev

Параметры scripts/dev.mjs:
  --no-browser  не открывать браузер
  --help        эта справка`);
}

async function reportLlmStatus(backendEnv) {
  const provider = (backendEnv.LLM_PROVIDER || "gigachat").trim().toLowerCase();
  try {
    const response = await fetch(
      `http://127.0.0.1:${API_PORT}/health`,
      { signal: AbortSignal.timeout(3000) }
    );
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const health = await response.json();
    if (health.llm_configured) {
      console.log(
        provider === "gemini" ? "LLM (Gemini): настроена" : "GigaChat: настроен"
      );
      return;
    }
    console.log(
      provider === "gemini"
        ? "LLM (Gemini): не настроена — ассистент работает в резервном режиме."
        : "GigaChat: не настроен — ассистент работает в резервном режиме."
    );
    console.log(
      provider === "gemini"
        ? "  Добавьте GEMINI_API_KEY и GEMINI_MODEL в backend/.env."
        : "  Добавьте GIGACHAT_CREDENTIALS в backend/.env и сертификат russian_trusted_root_ca_pem.crt в backend/certs/."
    );
  } catch {
    console.log(
      "GigaChat: не удалось проверить статус — /health недоступен."
    );
  }
}

async function main() {
  const args = new Set(process.argv.slice(2));
  const known = new Set(["--no-browser", "--help", "-h"]);
  const unknown = [...args].filter((value) => !known.has(value));
  if (unknown.length > 0) {
    fail(
      `неизвестный аргумент: ${unknown.join(" ")}. ` +
        "Доступны: --no-browser, --help."
    );
  }
  if (args.has("--help") || args.has("-h")) {
    printHelp();
    return;
  }

  const withBrowser = !args.has("--no-browser");

  console.log("EVRAZ HR Analytics — запуск проекта");
  checkNode();
  const backendEnv = { ...readBackendEnv(), ...process.env };

  const python = ensurePython();
  installPythonDeps(python);
  ensureNpmDeps();

  const ports = [API_PORT, WEB_PORT];
  const busy = [];
  for (const port of ports) {
    if (!(await portFree(port))) {
      busy.push(port);
    }
  }
  if (busy.length > 0) {
    const label = busy.length === 1 ? `порт ${busy[0]}` : `порты ${busy.join(", ")}`;
    const verb = busy.length === 1 ? "занят" : "заняты";
    fail(
      `${label} уже ${verb}. Вероятно, проект уже запущен — ` +
        "закройте старый экземпляр и повторите."
    );
  }

  launch(
    "Бэкенд (uvicorn)",
    python,
    [
      "-m",
      "uvicorn",
      "app.main:app",
      "--host",
      "127.0.0.1",
      "--port",
      String(API_PORT),
      "--reload",
    ],
    { cwd: backendDir, stdio: "inherit", env: backendEnv }
  );

  const bin = viteBin();
  if (!bin) {
    fail("Vite не найден после установки зависимостей. Удалите node_modules и повторите.");
  }
  launch("Фронтенд (Vite)", process.execPath, [bin], {
    cwd: frontendDir,
    stdio: "inherit",
  });

  if (!(await waitForPorts(ports, START_TIMEOUT_MS))) {
    if (!stopping) {
      stop(
        1,
        `\nСерверы не поднялись за ${START_TIMEOUT_MS / 1000} секунд. Проверьте вывод выше.`
      );
    }
    return;
  }

  const pageUrl = `http://127.0.0.1:${WEB_PORT}`;
  console.log("");
  console.log(`Приложение: ${pageUrl}`);
  console.log(`API:        http://127.0.0.1:${API_PORT} (документация: /docs)`);
  console.log("Остановка:  Ctrl+C");
  await reportLlmStatus(backendEnv);
  if (withBrowser) {
    openBrowser(pageUrl);
  }
}

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => stop(0, "\nОстанавливаю серверы…"));
}

main().catch((error) => {
  console.error(`\n[ошибка] ${error.message}`);
  stop(1);
});
