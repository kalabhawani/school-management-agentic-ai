"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const desktopDir = path.resolve(__dirname, "..");
const frontendDir = path.resolve(desktopDir, "../frontend");
const standaloneDir = path.join(frontendDir, ".next", "standalone");
const frontendNodeModules = path.join(frontendDir, "node_modules");
const standaloneNodeModules = path.join(standaloneDir, "node_modules");
const npmCommand = process.platform === "win32" ? "npm.cmd" : "npm";

function run(command, args, cwd, env) {
  const result = spawnSync(command, args, { cwd, env, stdio: "inherit", shell: process.platform === "win32" });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(command + " failed with exit code " + result.status);
}

function copyIfPresent(source, destination) {
  if (fs.existsSync(source)) {
    fs.mkdirSync(path.dirname(destination), { recursive: true });
    fs.cpSync(source, destination, { recursive: true, force: true });
  }
}

try {
  const env = {
    ...process.env,
    NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL || "https://school-management-agentic-ai.onrender.com",
  };
  console.log("Building the Career-Luv Next.js dashboard for desktop packaging...");
  run(npmCommand, ["run", "build"], frontendDir, env);

  const serverFile = path.join(standaloneDir, "server.js");
  if (!fs.existsSync(serverFile)) {
    throw new Error("Next.js standalone server was not generated: " + serverFile);
  }

  // Electron launches the standalone server with its packaged Electron binary.
  // Include the frontend's installed runtime dependencies explicitly so that
  // require("next") and Next.js runtime imports resolve in the installed app.
  const nextPackage = path.join(frontendNodeModules, "next", "package.json");
  if (!fs.existsSync(nextPackage)) {
    throw new Error("Next.js is not installed in frontend/node_modules. Run npm install in the frontend folder before packaging.");
  }
  fs.cpSync(frontendNodeModules, standaloneNodeModules, {
    recursive: true,
    force: true,
  });

  if (!fs.existsSync(path.join(standaloneNodeModules, "next", "package.json"))) {
    throw new Error("Next.js runtime dependency was not copied into the standalone desktop bundle.");
  }

  copyIfPresent(path.join(frontendDir, ".next", "static"), path.join(standaloneDir, ".next", "static"));
  copyIfPresent(path.join(frontendDir, "public"), path.join(standaloneDir, "public"));
  console.log("Standalone dashboard and Next.js runtime dependencies prepared at " + standaloneDir);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
