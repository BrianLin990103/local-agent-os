const { app, BrowserWindow, dialog, shell } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const http = require('http');

const PORT = 8765;
let runtime = null;
let mainWindow = null;

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
}

function runtimePaths() {
  if (app.isPackaged) {
    return { command: path.join(process.resourcesPath, 'runtime', 'local-agent-runtime.exe'), args: [] };
  }
  return { command: process.platform === 'win32' ? 'py.exe' : 'python3', args: [path.join(__dirname, '..', 'server.py')] };
}

function waitForRuntime(attempts = 40) {
  return new Promise((resolve, reject) => {
    const probe = () => {
      const req = http.get(`http://127.0.0.1:${PORT}/api/status`, (res) => {
        res.resume();
        if (res.statusCode === 200) return resolve();
        retry();
      });
      req.on('error', retry);
      req.setTimeout(800, () => { req.destroy(); retry(); });
    };
    const retry = () => {
      if (--attempts <= 0) return reject(new Error('Local Agent Runtime failed to start.'));
      setTimeout(probe, 250);
    };
    probe();
  });
}

function startRuntime() {
  const { command, args } = runtimePaths();
  const dataDir = path.join(app.getPath('userData'), 'data');
  runtime = spawn(command, args, {
    cwd: app.isPackaged ? path.dirname(command) : path.join(__dirname, '..'),
    env: { ...process.env, PORT: String(PORT), LOCAL_AGENT_DATA: dataDir },
    windowsHide: true,
  });
  runtime.on('error', (error) => console.error('Runtime error:', error));
  runtime.stderr?.on('data', (data) => console.error(String(data)));
}

async function createWindow() {
  startRuntime();
  try { await waitForRuntime(); } catch (error) {
    dialog.showErrorBox('Local Agent OS', '無法啟動本機 Agent Runtime。請重新安裝或查看日誌。');
    app.quit();
    return;
  }
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 850,
    minWidth: 900,
    minHeight: 620,
    title: 'Local Agent OS',
    backgroundColor: '#ffffff',
    show: false,
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false },
  });
  mainWindow.loadURL(`http://127.0.0.1:${PORT}`);
  mainWindow.once('ready-to-show', () => mainWindow.show());
  mainWindow.on('closed', () => { mainWindow = null; });
}

if (gotLock) {
  app.on('second-instance', () => {
    if (!mainWindow) return;
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.show();
    mainWindow.focus();
  });
  app.whenReady().then(createWindow);
}
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
app.on('before-quit', () => { if (runtime && !runtime.killed) runtime.kill(); });
app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
