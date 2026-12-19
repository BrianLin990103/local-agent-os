# Building Local Agent OS

## Windows prerequisites

- Python 3.11+
- Node.js 20+
- npm

## Development

```powershell
npm install
npm run dev
```

The Electron shell launches the local Python runtime and opens the GUI in a native window.

## Build the Windows installer

```powershell
npm run build:win
```

The build performs two steps:

1. PyInstaller bundles `server.py` and the static GUI into `runtime-dist/local-agent-runtime.exe`.
2. Electron Builder packages the shell and runtime into `dist/Local Agent OS Setup 0.1.0.exe`.

The installer creates a Start Menu entry and desktop shortcut. Runtime data is stored under the user's Electron `userData` directory, not beside the installed binaries.

## Architecture notes

The desktop shell is intentionally separated from the agent runtime:

- `desktop/main.js` owns the native window and runtime lifecycle.
- `desktop/preload.js` exposes a narrow isolated bridge.
- `server.py` owns the local HTTP API, memory store, event log, and optional desktop adapters.
- `index.html`, `styles.css`, and `app.js` are the GUI layer.

This mirrors the useful public design direction of Hermes Desktop—one reusable headless agent runtime behind multiple surfaces—without copying Hermes code.

## Release notes

Unsigned Windows builds may show a SmartScreen warning until the project has a code-signing certificate and reputation. For public releases, add signing and release automation before encouraging broad installation.
