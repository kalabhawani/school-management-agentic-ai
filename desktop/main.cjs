"use strict";

const { app, BrowserWindow, shell, dialog } = require("electron");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const http = require("node:http");
const net = require("node:net");
const path = require("node:path");

const appIconPath = path.join(__dirname, "assets", "career-luv.png");
let dashboardUrl = process.env.CAREER_LUV_DASHBOARD_URL || "http://localhost:3000";
let dashboardProcess = null;
let mainWindow = null;

function isAllowedDashboardUrl(rawUrl) {
  try { return new URL(rawUrl).origin === new URL(dashboardUrl).origin; }
  catch { return false; }
}

function waitForDashboard(url, child) {
  const startedAt = Date.now();
  return new Promise((resolve, reject) => {
    const retry = () => {
      if (child.exitCode !== null) return reject(new Error("The bundled Career-Luv dashboard stopped unexpectedly."));
      if (Date.now() - startedAt > 90000) return reject(new Error("Career-Luv dashboard did not start within 90 seconds."));
      setTimeout(poll, 400);
    };
    const poll = () => {
      if (child.exitCode !== null) return reject(new Error("The bundled Career-Luv dashboard stopped unexpectedly."));
      const request = http.get(url, (response) => {
        response.resume();
        if (response.statusCode && response.statusCode < 500) resolve();
        else retry();
      });
      request.setTimeout(1500, () => request.destroy());
      request.on("error", retry);
    };
    poll();
  });
}

async function startBundledDashboard() {
  const frontendDir = path.join(process.resourcesPath, "frontend");
  const serverFile = path.join(frontendDir, "server.js");
  if (!fs.existsSync(serverFile)) throw new Error("The bundled dashboard is missing. Please reinstall Career-Luv.");

  const port = 3000;
  const probe = net.createServer();
  await new Promise((resolve, reject) => {
    probe.once("error", reject);
    probe.listen(port, "127.0.0.1", () => probe.close(resolve));
  });

  dashboardUrl = "http://localhost:" + port;
  dashboardProcess = spawn(process.execPath, [serverFile], {
    cwd: frontendDir,
    env: { ...process.env, ELECTRON_RUN_AS_NODE: "1", NODE_ENV: "production", HOSTNAME: "0.0.0.0", PORT: String(port) },
    stdio: "ignore",
    windowsHide: true,
  });
  dashboardProcess.once("error", (error) => console.error("Unable to start bundled dashboard:", error));
  await waitForDashboard(dashboardUrl, dashboardProcess);
}

function stopBundledDashboard() {
  if (dashboardProcess && dashboardProcess.exitCode === null) {
    dashboardProcess.kill();
    dashboardProcess = null;
  }
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440, height: 940, minWidth: 1024, minHeight: 700,
    show: false, backgroundColor: "#f8fafc", icon: appIconPath,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      nodeIntegration: false, contextIsolation: true, sandbox: true, webSecurity: true
    }
  });
  mainWindow.once("ready-to-show", () => mainWindow.show());
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("https://")) void shell.openExternal(url);
    return { action: "deny" };
  });
  mainWindow.webContents.on("will-navigate", (event, targetUrl) => {
    if (!isAllowedDashboardUrl(targetUrl)) {
      event.preventDefault();
      if (targetUrl.startsWith("https://")) void shell.openExternal(targetUrl);
    }
  });
  void mainWindow.loadURL(dashboardUrl);
  mainWindow.on("closed", () => { mainWindow = null; });
}

app.whenReady().then(async () => {
  try {
    if (app.isPackaged) await startBundledDashboard();
    if (process.platform === "darwin" && app.dock) app.dock.setIcon(appIconPath);
    createWindow();
    app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
  } catch (error) {
    dialog.showErrorBox("Career-Luv could not start", error.message);
    app.quit();
  }
});

app.on("before-quit", stopBundledDashboard);
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
