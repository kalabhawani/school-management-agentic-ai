const { app, BrowserWindow, shell } = require("electron");
const path = require("node:path");

const isDev = !app.isPackaged;
const appIconPath = path.join(__dirname, "assets", "career-luv.png");
const dashboardUrl =
  process.env.CAREER_LUV_DASHBOARD_URL ||
  (isDev ? "http://localhost:3000" : "http://localhost:3000");

let mainWindow;

function isAllowedDashboardUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    const configured = new URL(dashboardUrl);
    return parsed.origin === configured.origin;
  } catch {
    return false;
  }
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 940,
    minWidth: 1024,
    minHeight: 700,
    show: false,
    backgroundColor: "#f8fafc",
    icon: appIconPath,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true
    }
  });

  mainWindow.once("ready-to-show", () => mainWindow.show());

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("https://")) {
      void shell.openExternal(url);
    }
    return { action: "deny" };
  });

  mainWindow.webContents.on("will-navigate", (event, targetUrl) => {
    if (!isAllowedDashboardUrl(targetUrl)) {
      event.preventDefault();
      if (targetUrl.startsWith("https://")) {
        void shell.openExternal(targetUrl);
      }
    }
  });

  void mainWindow.loadURL(dashboardUrl);

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  if (process.platform === "darwin" && app.dock) {
    app.dock.setIcon(appIconPath);
  }

  createWindow();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
