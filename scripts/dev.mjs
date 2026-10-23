import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const nextBin = path.join(root, "node_modules", "next", "dist", "bin", "next");
const forwarded = [];

for (let index = 0; index < process.argv.length; index += 1) {
  if (index < 2) continue;
  const argument = process.argv[index];
  if (argument === "--host") {
    forwarded.push("--hostname");
    continue;
  }
  if (argument.startsWith("--host=")) {
    forwarded.push(`--hostname=${argument.slice("--host=".length)}`);
    continue;
  }
  forwarded.push(argument);
}

const child = spawn(
  process.execPath,
  [nextBin, "dev", ...forwarded],
  { cwd: root, stdio: "inherit" },
);

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => child.kill(signal));
}

child.on("exit", (code, signal) => {
  process.exitCode = code ?? (signal ? 1 : 0);
});
child.on("error", (error) => {
  console.error(error);
  process.exitCode = 1;
});
