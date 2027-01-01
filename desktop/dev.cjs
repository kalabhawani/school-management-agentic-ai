const { spawn } = require("node:child_process");
const http = require("node:http");
const path = require("node:path");

const dashboardUrl = process.env.CAREER_LUV_DASHBOARD_URL || "http://localhost:3000";
const dashboardPort = Number(new URL(dashboardUrl).port || 80);
const frontendDir = path.resolve(__dirname, "../frontend");

function isDashboardResponding() {
  return new Promise((resolve) => {
    const request = http.get(dashboardUrl, (response) => {
      response.resume();
      resolve(response.statusCode < 500);
    });
    request.setTimeout(1200, () => request.destroy());
    request.on("error", () => resolve(false));
  });
}

function waitForDashboard(child) {
  return new Promise((resolve, reject) => {
    let settled = false;
    const timeout = setTimeout(() => finish(new Error("Timed out waiting for Next.js on " + dashboardUrl)), 120000);

    const finish = (error) => {
      if (settled) return;
      settled = true;
      clearTimeout(timeout);
      error ? reject(error) : resolve();
    };

    const poll = async () => {
      if (await isDashboardResponding()) return finish();
      if (child && child.exitCode !== null) return finish(new Error("Next.js exited before becoming ready."));
      setTimeout(poll, 500);
    };

    if (child) {
      child.once("exit", (code) => {
        if (!settled) finish(new Error("Next.js exited with code " + code));
      });
    }
    void poll();
  });
}

async function main() {
  let dashboardProcess = null;
  const alreadyRunning = await isDashboardResponding();

  if (alreadyRunning) {
    console.log("Using the existing dashboard at " + dashboardUrl);
  } else {
    console.log("Starting the Next.js dashboard at " + dashboardUrl);
    dashboardProcess = spawn(
      process.platform === "win32" ? "npm.cmd" : "npm",
      ["run", "dev", "--", "-p", String(dashboardPort)],
      { cwd: frontendDir, stdio: "inherit", env: process.env }
    );
    await waitForDashboard(dashboardProcess);
  }

  const electronProcess = spawn(
    process.execPath,
    [path.join(__dirname, "node_modules/electron/cli.js"), "."],
    { cwd: __dirname, stdio: "inherit", env: process.env }
  );

  const shutdown = () => {
    if (dashboardProcess && dashboardProcess.exitCode === null) dashboardProcess.kill("SIGTERM");
    if (electronProcess.exitCode === null) electronProcess.kill("SIGTERM");
  };

  process.once("SIGINT", shutdown);
  process.once("SIGTERM", shutdown);

  electronProcess.once("exit", (code, signal) => {
    if (dashboardProcess && dashboardProcess.exitCode === null) dashboardProcess.kill("SIGTERM");
    process.exitCode = code ?? (signal ? 1 : 0);
  });
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
